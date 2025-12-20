# workflow_designer.py
"""
Workflow Designer for loading workflow definitions from environment variables.
Handles JSON parsing from env vars and workflow definition creation.
Supports CEL (Common Expression Language) for conditional routing.
"""

import json
import logging
from typing import Dict, List, Set, Optional, Any

from .config import get_config
from .orchestrator_models import (
    WorkflowDefinition, 
    AgentConfig, 
    ExecutionConfig, 
    EdgeConfig,
    NodeConfig,
    AgentType,
    ExecutionPattern
)

logger = logging.getLogger(__name__)


class WorkflowDesigner:
    """Parses workflow definitions from environment variables"""
    
    @staticmethod
    def load_from_env() -> WorkflowDefinition:
        """
        Load workflow definition from environment variables via config.
        
        Expected configuration (from config.workflow):
        - nodes: JSON array of node definitions with name, type, agentRef, start, terminal
        - edges: JSON array of edge definitions with from, to, when, priority
        - agent_list: JSON array of agent configurations with agentName and agentUrl
        - {agent-name}-meta: Optional JSON object with agent metadata/schema
        
        Returns:
            WorkflowDefinition: Complete workflow definition
        """
        logger.info("Loading workflow definition from configuration")
        
        config = get_config()
        
        # Parse nodes from configuration
        nodes = WorkflowDesigner._parse_nodes_from_config(config)
        logger.info(f"✓ Loaded {len(nodes)} nodes from WORKFLOW_NODES")
        
        # Parse edges from configuration
        edges = WorkflowDesigner._parse_edges_from_config(config)
        logger.info(f"✓ Loaded {len(edges)} edges from WORKFLOW_EDGES")
        
        # Parse agents from configuration
        agents = WorkflowDesigner._parse_agents_from_config(nodes, config)
        logger.info(f"✓ Loaded {len(agents)} agents from AGENT_LIST")
        
        # Parse agent metadata
        WorkflowDesigner._enrich_agents_with_metadata(agents, config)
        
        # Parse and compile CEL conditions for edges
        WorkflowDesigner._parse_cel_conditions(edges)
        
        # Create execution configuration
        execution_config = ExecutionConfig(
            pattern=ExecutionPattern.CUSTOM,  # Node-based workflows are custom
            timeout=300,
            error_handling="fail_fast",
            edges=edges,
            nodes=nodes
        )
        
        # Create workflow definition
        workflow_def = WorkflowDefinition(
            name="env_based_node_workflow",
            version="1.0",
            description="Node-based workflow definition created from environment variables",
            agents=agents,
            tasks=[],  # Empty list for node-based workflows
            execution=execution_config
        )
        
        logger.info(f"Successfully created workflow definition: {workflow_def.name}")
        return workflow_def
    
    @staticmethod
    def _parse_nodes_from_config(config) -> List[NodeConfig]:
        """
        Parse node definitions from configuration.
        
        Expected format:
        config.workflow_nodes = '[{"name":"extract","type":"Agent","agentRef":"data-extraction-agent","start":true},...]'
        
        Returns:
            List[NodeConfig]: List of node configurations
        """
        nodes_str = config.workflow_nodes
        
        if not nodes_str or nodes_str == "[]":
            raise ValueError("WORKFLOW_NODES is required in configuration")
        
        try:
            nodes_data = json.loads(nodes_str)
        except json.JSONDecodeError as e:
            logger.exception(f"Invalid JSON in WORKFLOW_NODES: {e}")
            raise ValueError(f"Invalid JSON in WORKFLOW_NODES: {e}") from e
        
        if not isinstance(nodes_data, list):
            raise ValueError("WORKFLOW_NODES must be a JSON array")
        
        nodes = []
        for idx, node_data in enumerate(nodes_data):
            try:
                node = NodeConfig(**node_data)
                nodes.append(node)
                logger.debug(f"Parsed node: {node.name} (type={node.type}, agentRef={node.agent_ref})")
            except Exception as e:
                logger.exception(f"Failed to parse node at index {idx}: {e}")
                raise ValueError(f"Failed to parse node at index {idx}: {e}") from e
        
        # Validate that there's at least one start node
        start_nodes = [n for n in nodes if n.start]
        if not start_nodes:
            logger.warning("No start node found in WORKFLOW_NODES")
        
        # Validate that there's at least one terminal node
        terminal_nodes = [n for n in nodes if n.terminal]
        if not terminal_nodes:
            logger.warning("No terminal node found in configuration")
        
        return nodes
    
    @staticmethod
    def _parse_edges_from_config(config) -> List[EdgeConfig]:
        """
        Parse edge definitions from configuration.
        
        Expected format:
        config.workflow_edges = '[{"from":"extract","to":"process"},...]'
        
        Returns:
            List[EdgeConfig]: List of edge configurations
        """
        edges_str = config.workflow_edges
        
        if not edges_str or edges_str == "[]":
            raise ValueError("WORKFLOW_EDGES is required in configuration")
        
        try:
            edges_data = json.loads(edges_str)
        except json.JSONDecodeError as e:
            logger.exception(f"Invalid JSON in WORKFLOW_EDGES: {e}")
            raise ValueError(f"Invalid JSON in WORKFLOW_EDGES: {e}") from e
        
        if not isinstance(edges_data, list):
            raise ValueError("WORKFLOW_EDGES must be a JSON array")
        
        edges = []
        for idx, edge_data in enumerate(edges_data):
            try:
                # Map 'from' and 'to' to 'from_agent' and 'to_agent'
                edge_config_data = {
                    'from_agent': edge_data.get('from'),
                    'to_agent': edge_data.get('to'),
                    'condition': edge_data.get('when'),  # 'when' maps to 'condition'
                    'priority': edge_data.get('priority'),
                    'transform': edge_data.get('transform'),
                    'weight': edge_data.get('weight', 1.0)
                }
                
                edge = EdgeConfig(**edge_config_data)
                edges.append(edge)
                logger.debug(f"Parsed edge: {edge.from_agent} -> {edge.to_agent} (priority={edge.priority})")
            except Exception as e:
                logger.exception(f"Failed to parse edge at index {idx}: {e}")
                raise ValueError(f"Failed to parse edge at index {idx}: {e}") from e
        
        return edges
    
    @staticmethod
    def _parse_agents_from_config(nodes: List[NodeConfig], config) -> List[AgentConfig]:
        """
        Parse agent configurations directly from AGENT_LIST in config.
        Creates agent configs for all agents defined in AGENT_LIST.
        
        Args:
            nodes: List of node configurations (used to validate references)
            config: Application configuration containing workflow_agent_list
            
        Returns:
            List[AgentConfig]: List of agent configurations
        """
        # Parse agent list from configuration
        agent_list_str = config.workflow_agent_list
        logger.info(f"AGENT_LIST string length: {len(agent_list_str) if agent_list_str else 0}")
        logger.debug(f"AGENT_LIST content preview: {agent_list_str[:200] if agent_list_str else 'empty'}")
        
        if not agent_list_str or agent_list_str == "[]":
            logger.warning("AGENT_LIST is empty or not configured")
            return []
        
        try:
            agent_list_data = json.loads(agent_list_str)
            logger.info(f"Parsed {len(agent_list_data)} agents from AGENT_LIST")
        except json.JSONDecodeError as e:
            logger.exception(f"Invalid JSON in AGENT_LIST: {e}")
            raise ValueError(f"Invalid JSON in AGENT_LIST: {e}") from e
        
        if not isinstance(agent_list_data, list):
            raise ValueError("AGENT_LIST must be a JSON array")
        
        # Get agent references from nodes for validation
        node_agent_refs = {node.agent_ref for node in nodes if node.agent_ref}
        logger.debug(f"Agent refs in nodes: {node_agent_refs}")
        
        agents = []
        
        for agent_data in agent_list_data:
            if not isinstance(agent_data, dict):
                logger.warning(f"Skipping invalid agent entry (not a dict): {agent_data}")
                continue
            
            agent_name = agent_data.get('agentName')
            agent_url = agent_data.get('agentUrl')
            
            if not agent_name:
                logger.warning(f"Skipping agent entry without 'agentName': {agent_data}")
                continue
            
            if not agent_url:
                config = get_config()
                logger.warning(f"Agent '{agent_name}' has no 'agentUrl', using default")
                agent_url = f"http://localhost:{config.port}/{agent_name}"
            
            # Use agent_name as the ID (matches node.agent_ref)
            agent_id = agent_name
            
            # Create agent display name
            display_base = agent_name.replace('-agent', '') if agent_name.endswith('-agent') else agent_name
            display_name = display_base.replace('-', ' ').replace('_', ' ').title() + " Agent"
            
            # Extract schema from response.schema or responseFormat
            metadata = {}
            
            # Try 'response' object (preferred format)
            if 'response' in agent_data and isinstance(agent_data['response'], dict):
                if 'schema' in agent_data['response']:
                    metadata['response_schema'] = agent_data['response']['schema']
                    logger.info(f"✓ Schema loaded for '{agent_name}' from AGENT_LIST.response.schema")
            
            # Fallback: Try 'responseFormat' (legacy format - JSON string)
            elif 'responseFormat' in agent_data:
                response_format = agent_data['responseFormat']
                # If it's a string, parse it as JSON
                if isinstance(response_format, str):
                    try:
                        response_obj = json.loads(response_format)
                        if 'schema' in response_obj:
                            metadata['response_schema'] = response_obj['schema']
                            logger.info(f"✓ Schema loaded for '{agent_name}' from AGENT_LIST.responseFormat (parsed)")
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse responseFormat for '{agent_name}': {e}")
                elif isinstance(response_format, dict) and 'schema' in response_format:
                    metadata['response_schema'] = response_format['schema']
                    logger.info(f"✓ Schema loaded for '{agent_name}' from AGENT_LIST.responseFormat")
            
            if metadata:
                logger.info(f"  Metadata for '{agent_name}': {list(metadata.keys())}")
            
            agent_config = AgentConfig(
                id=agent_id,
                name=display_name,
                type=AgentType.A2A_AGENT,
                url=agent_url,
                instructions=None,
                description=f"Agent for {display_base.replace('-', ' ').replace('_', ' ')} operations",
                timeout=60,
                retry_count=3,
                metadata=metadata
            )
            
            agents.append(agent_config)
            logger.info(f"Created agent config: {agent_id} -> {agent_url}")
        
        # Validate that all node agent_refs have corresponding agents
        agent_ids = {a.id for a in agents}
        missing_refs = node_agent_refs - agent_ids
        if missing_refs:
            logger.warning(f"Nodes reference agents not found in AGENT_LIST: {missing_refs}")
        
        return agents
    
    @staticmethod
    def _enrich_agents_with_metadata(agents: List[AgentConfig], config) -> None:
        """
        Validate that agent schemas were loaded correctly.
        Schemas are now extracted from AGENT_LIST.response.schema during agent creation.
        
        Args:
            agents: List of agent configurations to validate
            config: Application configuration
        """
        for agent in agents:
            if agent.metadata and 'response_schema' in agent.metadata:
                schema = agent.metadata['response_schema']
                logger.debug(f"Agent '{agent.id}' has response schema configured")
                
                # Log schema details
                if 'schema' in schema:
                    required = schema['schema'].get('required', [])
                    if required:
                        logger.debug(f"  Required fields: {', '.join(required)}")
            else:
                logger.debug(f"Agent '{agent.id}' has no response schema")
    
    
    @staticmethod
    def _generate_schema_instructions(schema_data: Dict[str, Any], agent_name: str) -> str:
        """
        Generate instructions for the agent to produce output according to the schema.
        
        Args:
            schema_data: The schema definition (JSON Schema format)
            agent_name: Name of the agent
            
        Returns:
            str: Generated instructions text
        """
        instructions = [
            "=== STRUCTURED OUTPUT REQUIREMENT ===",
            f"You MUST generate your output according to the following schema:",
            ""
        ]
        
        # Extract schema details
        if 'schema' in schema_data:
            schema = schema_data['schema']
            
            # Add type information
            schema_type = schema.get('type', 'object')
            instructions.append(f"Output Type: {schema_type}")
            instructions.append("")
            
            # Add required fields
            required_fields = schema.get('required', [])
            if required_fields:
                instructions.append("REQUIRED FIELDS:")
                for field in required_fields:
                    instructions.append(f"  - {field}")
                instructions.append("")
            
            # Add field descriptions and types
            properties = schema.get('properties', {})
            if properties:
                instructions.append("OUTPUT FIELDS:")
                for field_name, field_spec in properties.items():
                    field_type = field_spec.get('type', 'any')
                    field_desc = field_spec.get('description', 'No description')
                    is_required = "REQUIRED" if field_name in required_fields else "optional"
                    
                    instructions.append(f"  • {field_name} ({field_type}) [{is_required}]")
                    instructions.append(f"    {field_desc}")
                    
                    # Add enum values if present
                    if 'enum' in field_spec:
                        enum_values = ', '.join([f'"{v}"' for v in field_spec['enum']])
                        instructions.append(f"    Allowed values: {enum_values}")
                    
                    # Add range constraints if present
                    if 'minimum' in field_spec or 'maximum' in field_spec:
                        min_val = field_spec.get('minimum', 'N/A')
                        max_val = field_spec.get('maximum', 'N/A')
                        instructions.append(f"    Range: {min_val} to {max_val}")
                    
                    instructions.append("")
        else:
            # Fallback if schema structure is different
            instructions.append(f"Schema: {json.dumps(schema_data, indent=2)}")
        
        instructions.extend([
            "IMPORTANT:",
            "- Your output MUST be valid JSON matching this schema",
            "- All REQUIRED fields must be present in your response",
            "- Follow the data types and constraints specified",
            "- Do not include additional fields not defined in the schema",
            "========================================="
        ])
        
        return "\n".join(instructions)
    
    @staticmethod
    def _parse_cel_conditions(edges: List[EdgeConfig]) -> None:
        """
        Parse and compile CEL conditions for all edges.
        
        Args:
            edges: List of edge configurations to parse (modified in-place)
        """
        from .cel_utils import get_cel_evaluator
        
        evaluator = get_cel_evaluator()
        
        if not evaluator.available:
            logger.warning("CEL evaluator not available. Condition parsing will be skipped.")
            return
        
        for edge in edges:
            if edge.condition:
                try:
                    # Parse and compile the CEL expression
                    program = evaluator.parse_expression(edge.condition)
                    if program:
                        edge._parsed_condition = program
                        logger.debug(f"Successfully parsed CEL condition for edge {edge.from_agent} -> {edge.to_agent}")
                    else:
                        logger.error(f"Failed to parse CEL condition for edge {edge.from_agent} -> {edge.to_agent}")
                        logger.error(f"Condition: {edge.condition}")
                except Exception as e:
                    logger.exception(f"Error parsing CEL condition for edge {edge.from_agent} -> {edge.to_agent}: {e}")
                    logger.error(f"Condition: {edge.condition}")
    
    @staticmethod
    def validate_workflow_structure(workflow: WorkflowDefinition) -> bool:
        """
        Validate the workflow structure for consistency.
        
        Args:
            workflow: Workflow definition to validate
            
        Returns:
            bool: True if valid, raises ValueError otherwise
        """
        # Validate that all edge references exist in nodes
        nodes = workflow.execution.nodes or []
        node_names = {node.name for node in nodes}
        
        for edge in workflow.execution.edges:
            if edge.from_agent not in node_names:
                raise ValueError(f"Edge references unknown node: {edge.from_agent}")
            if edge.to_agent not in node_names:
                raise ValueError(f"Edge references unknown node: {edge.to_agent}")
        
        # Validate that all agent refs exist in agents
        agent_ids = {agent.id for agent in workflow.agents}
        
        for node in nodes:
            if node.agent_ref:
                # Convert agent_ref to agent_id format for comparison
                agent_id = node.agent_ref.replace('-agent', '') if node.agent_ref.endswith('-agent') else node.agent_ref
                if agent_id not in agent_ids:
                    raise ValueError(f"Node '{node.name}' references unknown agent: {node.agent_ref}")
        
        logger.info("Workflow structure validation passed")
        return True
