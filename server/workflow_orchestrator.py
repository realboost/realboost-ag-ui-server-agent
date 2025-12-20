# workflow_orchestrator.py
"""
Dynamic Workflow Orchestrator using Microsoft Agent Framework.
Supports YAML/JSON workflow definitions and A2A protocol.
"""

import asyncio
import json
import time
import uuid
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Union

from agent_framework import (
    ChatMessage, 
    Role, 
    SequentialBuilder, 
    WorkflowOutputEvent,
    executor,
    WorkflowContext,
    BaseAgent,
    ChatAgent,
    WorkflowBuilder,
    Edge,
    Workflow
)
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework.a2a import A2AAgent
from typing import Union

from .orchestrator_models import (
    WorkflowDefinition, 
    OrchestrationRequest, 
    OrchestrationResponse,
    AgentConfig, 
    AgentType, 
    ExecutionPattern,
    AgentExecutionResult,
    CheckpointConfig,
    EdgeConfig
)
from .agent_factory import AgentFactory
from .config import get_config
from .workflow_input_sources import (
    WorkflowInputSource,
    WorkflowInputFacade
)
from .checkpoint_manager import CheckpointManager
from .workflow_designer import WorkflowDesigner
from .response_summarizer import ResponseSummarizer
from .schema_transformer import get_schema_transformer  # For CEL condition evaluation only

# Initialize configuration and logger
config = get_config()
logger = logging.getLogger(__name__)


class WorkflowExecutor:
    """Executes workflows using Agent Framework with proper executor, edges, events, and checkpoints"""
    
    def __init__(self, agent_factory: AgentFactory):
        self.agent_factory = agent_factory
        self.execution_results: List[AgentExecutionResult] = []
        self.checkpoints: Dict[str, Any] = {}
        self.event_handlers: List[Any] = []
        self.workflow_context: Optional[WorkflowContext] = None
    
    async def execute_workflow(self, workflow: WorkflowDefinition, 
                              input_data: str, streaming_callback=None) -> List[ChatMessage]:
        """Execute a complete workflow using Microsoft Agent Framework WorkflowBuilder
        
        Args:
            workflow: Workflow definition
            input_data: Input data for the workflow
            streaming_callback: Optional async callback function for streaming chunks (for terminal nodes)
        """
        self.execution_results.clear()
        
        # Create agents with enhanced configurations
        agents = await self._create_agents(workflow.agents)
        
        # Use SequentialBuilder for native Agent Framework execution (as per documentation)
        if workflow.execution.pattern == ExecutionPattern.SEQUENTIAL:
            return await self._execute_with_sequential_builder(agents, input_data, workflow)
        elif workflow.execution.pattern == ExecutionPattern.PARALLEL:
            # Pure parallel execution using asyncio
            return await self._execute_with_parallel_execution(agents, input_data, workflow)
        elif workflow.execution.pattern == ExecutionPattern.CUSTOM:
            # Complex workflows with branching, parallel, and conditional routing
            return await self._execute_with_complex_workflow(agents, input_data, workflow, streaming_callback)
        else:
            raise ValueError(f"Unsupported execution pattern: {workflow.execution.pattern}")
    
    async def execute_workflow_stream(self, workflow: WorkflowDefinition, 
                                     input_data: str):
        """Execute workflow and stream ChatMessage events as they arrive from terminal nodes"""
        from typing import AsyncIterator
        
        self.execution_results.clear()
        
        # Create agents with enhanced configurations
        agents = await self._create_agents(workflow.agents)
        
        # Only CUSTOM pattern supports streaming for now
        if workflow.execution.pattern == ExecutionPattern.CUSTOM:
            async for message in self._execute_with_complex_workflow_stream(agents, input_data, workflow):
                yield message
        elif workflow.execution.pattern == ExecutionPattern.SEQUENTIAL:
            # Fallback: execute and yield all results at once
            results = await self._execute_with_sequential_builder(agents, input_data, workflow)
            for msg in results:
                yield msg
        elif workflow.execution.pattern == ExecutionPattern.PARALLEL:
            # Fallback: execute and yield all results at once
            results = await self._execute_with_parallel_execution(agents, input_data, workflow)
            for msg in results:
                yield msg
        else:
            raise ValueError(f"Unsupported execution pattern: {workflow.execution.pattern}")
    
    async def _create_agents(self, agent_configs: List[AgentConfig]) -> Dict[str, BaseAgent]:
        """Create all agents from configurations"""
        agents = {}
        for config in agent_configs:
            try:
                agent = await self.agent_factory.create_agent(config)
                agents[config.id] = agent
            except Exception as e:
                logger.exception(f"Failed to create agent {config.id}: {e}")
                raise RuntimeError(f"Failed to create agent {config.id}: {str(e)}") from e
        return agents
    
    async def _execute_with_sequential_builder(self, agents: Dict[str, BaseAgent], 
                                              input_data: str, workflow: WorkflowDefinition) -> List[ChatMessage]:
        """Execute workflow using Microsoft Agent Framework's SequentialBuilder (as per documentation)"""
        try:
            # Create ordered list of agents based on workflow edges
            ordered_agents = []
            
            if workflow.execution.edges:
                # Build execution order from edges
                agent_order = []
                edge_map = {}
                
                # Create edge mapping
                for edge in workflow.execution.edges:
                    from_id = getattr(edge, 'from', getattr(edge, 'from_agent', None))
                    to_id = getattr(edge, 'to', getattr(edge, 'to_agent', None))
                    if from_id and to_id:
                        edge_map[from_id] = to_id
                
                # Find the starting agent (no incoming edges)
                all_agents = {agent.id for agent in workflow.agents}
                target_agents = set(edge_map.values())
                start_agents = all_agents - target_agents
                
                if start_agents:
                    current = list(start_agents)[0]  # Take first start agent
                    agent_order.append(current)
                    
                    # Follow the chain
                    while current in edge_map:
                        current = edge_map[current]
                        agent_order.append(current)
                        
                # Create ordered agent list
                for agent_id in agent_order:
                    if agent_id in agents:
                        ordered_agents.append(agents[agent_id])
                        logger.info(f"Added agent '{agent_id}' to sequential execution order")
            else:
                # If no edges, use all agents in definition order
                for agent_config in workflow.agents:
                    if agent_config.id in agents:
                        ordered_agents.append(agents[agent_config.id])
            
            if not ordered_agents:
                raise ValueError("No agents found for sequential execution")
            
            # Build sequential workflow using SequentialBuilder
            sequential_workflow = SequentialBuilder().participants(ordered_agents).build()
            logger.info(f"✅ Built sequential workflow with {len(ordered_agents)} agents")
            
            # Execute the workflow using run_stream() and collect WorkflowCompletedEvent
            start_time = time.time()
            logger.info(f"🚀 Executing Sequential workflow with input: {input_data[:200]}...")
            
            completion = None
            async for event in sequential_workflow.run_stream(input_data):
                if hasattr(event, '__class__'):
                    event_name = event.__class__.__name__
                    logger.info(f"Sequential workflow event: {event_name}")
                    
                    # Log event data for debugging
                    if hasattr(event, 'data') and event.data:
                        logger.info(f"Event data type: {type(event.data)}")
                    
                    # Look for WorkflowCompletedEvent or WorkflowOutputEvent
                    if event_name == 'WorkflowCompletedEvent':
                        completion = event
                        logger.info("Received WorkflowCompletedEvent from Sequential workflow")
                        break
                    elif event_name == 'WorkflowOutputEvent':
                        completion = event
                        logger.info("Received WorkflowOutputEvent from Sequential workflow - this might contain the conversation!")
                        # Don't break yet, continue to see if there's a WorkflowCompletedEvent
            
            execution_time = time.time() - start_time
            logger.info(f"✅ Sequential workflow execution completed in {execution_time:.2f}s")
            
            # Extract final conversation from WorkflowCompletedEvent.data (as per documentation)
            result_messages = []
            if completion and hasattr(completion, 'data') and completion.data:
                logger.info("Extracting final conversation from Sequential WorkflowCompletedEvent.data")
                messages = completion.data
                
                if isinstance(messages, list):
                    logger.info(f"Got {len(messages)} messages from sequential workflow")
                    # Convert to ChatMessage objects
                    for i, msg in enumerate(messages):
                        if isinstance(msg, ChatMessage):
                            result_messages.append(msg)
                            if hasattr(msg, 'text') and msg.text:
                                logger.info(f"Sequential Message {i+1}: {msg.text[:100]}...")
                        else:
                            # Convert other message types to ChatMessage
                            chat_msg = ChatMessage(
                                role=Role.ASSISTANT,
                                text=str(msg)
                            )
                            result_messages.append(chat_msg)
                            logger.info(f"Sequential Message {i+1} (converted): {str(msg)[:100]}...")
                else:
                    # Single message response
                    result_messages = [ChatMessage(
                        role=Role.ASSISTANT,
                        text=str(messages)
                    )]
                    logger.info(f"Sequential single message: {str(messages)[:100]}...")
            else:
                logger.warning("No WorkflowCompletedEvent received from Sequential workflow")
                result_messages = [ChatMessage(
                    role=Role.ASSISTANT,
                    text=f"Sequential workflow '{workflow.name}' completed but no conversation was captured"
                )]
            
            # Record execution results for each agent
            actual_result_text = ""
            if result_messages and len(result_messages) > 0:
                # Use the last message as the final result (final agent response)
                final_msg = result_messages[-1]
                if hasattr(final_msg, 'text') and final_msg.text:
                    actual_result_text = final_msg.text
                else:
                    actual_result_text = str(final_msg)
            
            # Record results for all agents in the workflow
            for agent_config in workflow.agents:
                self.execution_results.append(AgentExecutionResult(
                    agent_id=agent_config.id,
                    agent_name=agent_config.name,
                    task_id=agent_config.id,
                    status="success",
                    result=actual_result_text,
                    execution_time=execution_time / len(workflow.agents),
                    metadata={
                        "execution_method": "SequentialBuilder",
                        "workflow_name": workflow.name,
                        "agent_description": getattr(agent_config, 'description', f'Agent {agent_config.id}'),
                        "total_agents": len(ordered_agents)
                    }
                ))
            
            return result_messages
            
        except Exception as e:
            error_msg = f"SequentialBuilder execution error: {str(e)}"
            logger.exception(error_msg)
            
            # Record error for all agents
            for agent_config in workflow.agents:
                self.execution_results.append(AgentExecutionResult(
                    agent_id=agent_config.id,
                    agent_name=agent_config.name,
                    task_id=agent_config.id,
                    status="failed",
                    error=str(e),
                    execution_time=0,
                    metadata={
                        "execution_method": "SequentialBuilder", 
                        "workflow_name": workflow.name,
                        "exception_type": type(e).__name__
                    }
                ))
            
            # Return error as ChatMessage
            return [ChatMessage(
                role=Role.ASSISTANT,
                text=str(e)
            )]

    
    async def _create_checkpoint_manager(self, checkpoint_config) -> Optional['CheckpointManager']:
        """Create checkpoint manager for workflow state persistence"""
        if not checkpoint_config.enabled:
            return None
            
        return CheckpointManager(
            storage_path=checkpoint_config.storage_path,
            save_interval=checkpoint_config.save_interval,
            max_checkpoints=checkpoint_config.max_checkpoints
        )
    
    async def _execute_with_parallel_execution(self, agents: Dict[str, BaseAgent], 
                                               input_data: str, workflow: WorkflowDefinition) -> List[ChatMessage]:
        """
        Execute workflow with pure parallel execution (all agents run concurrently).
        Uses asyncio.gather for parallel execution.
        
        Args:
            agents: Dictionary of created agents
            input_data: Input data for the workflow
            workflow: Workflow definition
            
        Returns:
            List[ChatMessage]: Combined results from all agents
        """
        start_time = time.time()
        logger.info(f"Executing workflow '{workflow.name}' with parallel execution pattern")
        
        try:
            # Prepare input message
            input_message = ChatMessage(role=Role.USER, text=input_data)
            
            # Create tasks for all agents to run in parallel
            async def run_agent(agent_config: AgentConfig, agent: BaseAgent):
                """Run a single agent and return its result"""
                try:
                    agent_start = time.time()
                    logger.info(f"Starting parallel execution of agent: {agent_config.name}")
                    
                    # Create a simple workflow for this agent and run it
                    simple_workflow = SequentialBuilder().participants([agent]).build()  # type: ignore
                    result_text = ""
                    
                    async for event in simple_workflow.run_stream(input_data):
                        if hasattr(event, '__class__') and event.__class__.__name__ == 'WorkflowCompletedEvent':
                            if hasattr(event, 'data') and event.data:
                                messages = event.data
                                if isinstance(messages, list) and len(messages) > 0:
                                    last_msg = messages[-1]
                                    if hasattr(last_msg, 'text'):
                                        result_text = last_msg.text
                                    else:
                                        result_text = str(last_msg)
                            break
                    
                    agent_time = time.time() - agent_start
                    
                    # Record success
                    self.execution_results.append(AgentExecutionResult(
                        agent_id=agent_config.id,
                        agent_name=agent_config.name,
                        task_id=agent_config.id,
                        status="success",
                        result=result_text,
                        execution_time=agent_time,
                        metadata={
                            "execution_method": "parallel",
                            "workflow_name": workflow.name
                        }
                    ))
                    
                    return ChatMessage(role=Role.ASSISTANT, text=result_text)
                    
                except Exception as e:
                    agent_time = time.time() - agent_start if 'agent_start' in locals() else 0
                    logger.exception(f"Agent {agent_config.name} failed: {e}")
                    
                    # Record failure
                    self.execution_results.append(AgentExecutionResult(
                        agent_id=agent_config.id,
                        agent_name=agent_config.name,
                        task_id=agent_config.id,
                        status="failed",
                        error=str(e),
                        execution_time=agent_time,
                        metadata={
                            "execution_method": "parallel",
                            "workflow_name": workflow.name,
                            "exception_type": type(e).__name__
                        }
                    ))
                    
                    # Return error message
                    return ChatMessage(role=Role.ASSISTANT, text=f"Error in {agent_config.name}: {str(e)}")
            
            # Execute all agents in parallel using asyncio.gather
            tasks = [run_agent(agent_config, agents[agent_config.id]) 
                    for agent_config in workflow.agents]
            results = await asyncio.gather(*tasks, return_exceptions=False)
            
            # Results are already ChatMessages
            result_messages = list(results)
            
            execution_time = time.time() - start_time
            logger.info(f"Parallel execution completed in {execution_time:.2f}s with {len(result_messages)} results")
            
            return result_messages
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Parallel execution error: {str(e)}"
            logger.exception(error_msg)
            
            return [ChatMessage(role=Role.ASSISTANT, text=error_msg)]
    
    def _build_native_workflow(self, agents: Dict[str, BaseAgent], workflow: WorkflowDefinition) -> Workflow:
        """
        Build an Agent Framework native Workflow from .env configuration.
        
        Uses WorkflowBuilder to create a workflow with:
        - Agents as workflow nodes
        - Edges with conditional routing (CEL expressions wrapped in lambdas)
        
        Args:
            agents: Dictionary of created agents
            workflow: Workflow definition with nodes and edges
            
        Returns:
            Workflow: Agent Framework native workflow ready for execution
        """
        nodes = workflow.execution.nodes or []
        edges = workflow.execution.edges or []
        
        logger.info(f"Building native workflow '{workflow.name}' with {len(nodes)} nodes and {len(edges)} edges")
        
        builder = WorkflowBuilder()
        
        # Create node map for lookups
        node_map = {node.name: node for node in nodes}
        
        # Add agents to workflow builder
        # Map node names to agent refs
        node_to_agent_ref = {}
        for node in nodes:
            if node.agent_ref and node.agent_ref in agents:
                agent = agents[node.agent_ref]
                builder.add_agent(agent, id=node.name)  # type: ignore - BaseAgent works with WorkflowBuilder
                node_to_agent_ref[node.name] = node.agent_ref
                logger.info(f"Added agent '{node.agent_ref}' as node '{node.name}'")
            else:
                logger.warning(f"Node '{node.name}' has no valid agent_ref or agent not found")
        
        # Set start executor (first node marked as start=True or first node without incoming edges)
        start_node = None
        incoming_nodes = set(getattr(edge, 'to', getattr(edge, 'to_agent', None)) for edge in edges)
        for node in nodes:
            if node.start or (node.name not in incoming_nodes):
                start_node = node
                break
        
        if start_node:
            builder.set_start_executor(start_node.name)
            logger.info(f"Set start executor: {start_node.name}")
        else:
            logger.warning("No start node found!")
        
        # Add edges with conditional routing
        for edge in edges:
            from_node_name = getattr(edge, 'from', getattr(edge, 'from_agent', None))
            to_node_name = getattr(edge, 'to', getattr(edge, 'to_agent', None))
            
            if not from_node_name or not to_node_name:
                logger.warning(f"Edge missing from or to: {edge}")
                continue
            
            # Get the actual agent objects for the edge (WorkflowBuilder needs agent objects, not names)
            from_agent_ref = node_to_agent_ref.get(from_node_name)
            to_agent_ref = node_to_agent_ref.get(to_node_name)
            
            if not from_agent_ref or not to_agent_ref:
                logger.warning(f"Cannot find agent refs for edge {from_node_name} -> {to_node_name}")
                continue
            
            if from_agent_ref not in agents or to_agent_ref not in agents:
                logger.warning(f"Cannot find agents for edge {from_node_name} -> {to_node_name}")
                continue
            
            from_agent = agents[from_agent_ref]
            to_agent = agents[to_agent_ref]
            
            # Create condition lambda if edge has CEL expression
            condition_fn = None
            if edge.condition:
                # Get agent config for response schema
                agent_config = next((a for a in workflow.agents if a.id == from_agent_ref), None)
                
                # Create lambda that evaluates CEL condition
                # The state parameter contains the workflow execution state
                def make_condition_lambda(cel_expression: str, agent_cfg, edge_obj):
                    def condition_lambda(state: Any) -> bool:
                        """
                        Evaluate CEL condition on workflow state.
                        
                        Agent Framework passes the workflow state to this function.
                        We need to extract the message, convert to structured format, and evaluate CEL.
                        """
                        try:
                            logger.info(f"🔍 Condition evaluation for edge with CEL: {cel_expression}")
                            logger.info(f"🔍 State type: {type(state)}")
                            
                            # Agent Framework passes AgentExecutorResponse as state
                            # Extract the actual agent response (not user input!)
                            last_message = None
                            result_text = None
                            
                            # Try to get agent_run_response first (contains actual agent output)
                            if hasattr(state, 'agent_run_response') and state.agent_run_response:  # type: ignore
                                agent_response = state.agent_run_response  # type: ignore
                                logger.info(f"📨 Found agent_run_response: {type(agent_response)}")
                                
                                # Check if response has a 'response' attribute with the actual text
                                if hasattr(agent_response, 'response'):
                                    response_content = agent_response.response
                                    logger.info(f"📨 agent_run_response.response type: {type(response_content)}")
                                    
                                    # If it's a ChatMessage or has text attribute
                                    if hasattr(response_content, 'text'):
                                        result_text = response_content.text
                                        logger.info(f"� Extracted from agent_run_response.response.text")
                                    # If response is a string (like response_id), check usage_details or value
                                    elif hasattr(agent_response, 'value') and hasattr(agent_response.value, 'text'):
                                        result_text = agent_response.value.text
                                        logger.info(f"📝 Extracted from agent_run_response.value.text")
                                    elif hasattr(agent_response, 'usage_details'):
                                        # Sometimes the actual response is in usage_details or other fields
                                        logger.info(f"📨 Checking usage_details: {agent_response.usage_details}")
                            
                            # Fallback: Try full_conversation, but get the LAST message (agent response, not user input)
                            if not result_text and hasattr(state, 'full_conversation') and state.full_conversation:  # type: ignore
                                conv = state.full_conversation  # type: ignore
                                logger.info(f"📨 full_conversation length: {len(conv)}")
                                
                                # Get last message (agent's response), not first (user's input)
                                if len(conv) > 1:
                                    last_message = conv[-1]  # Last message should be agent response
                                    logger.info(f"📨 Using LAST message from full_conversation (index {len(conv)-1})")
                                elif len(conv) == 1:
                                    last_message = conv[0]
                                    logger.info(f"📨 Using only message from full_conversation")
                                
                                if last_message:
                                    result_text = last_message.text if hasattr(last_message, 'text') else str(last_message)
                            
                            # Last resort: convert state to string
                            if not result_text:
                                result_text = str(state)
                                logger.warning("⚠️ Could not extract message properly, using str(state)")
                            
                            logger.info(f"📝 Extracted text ({len(result_text)} chars): {result_text[:300]}...")
                            
                            # Extract user query (first message in conversation)
                            user_query = None
                            if hasattr(state, 'full_conversation') and state.full_conversation:  # type: ignore
                                conv = state.full_conversation  # type: ignore
                                if len(conv) > 0:
                                    first_message = conv[0]
                                    user_query = first_message.text if hasattr(first_message, 'text') else str(first_message)
                                    logger.info(f"👤 User query: {user_query[:200]}...")
                            
                            # Convert to structured format if agent has response schema
                            structured_data = None
                            if agent_cfg and agent_cfg.metadata and 'response_schema' in agent_cfg.metadata:
                                schema = agent_cfg.metadata['response_schema']
                                transformer = get_schema_transformer(self.agent_factory)
                                
                                # Need to run async transformer in sync context
                                import asyncio
                                try:
                                    loop = asyncio.get_event_loop()
                                    if loop.is_running():
                                        # Can't use await in sync context, use run_until_complete in thread
                                        import concurrent.futures
                                        with concurrent.futures.ThreadPoolExecutor() as pool:
                                            future = pool.submit(
                                                asyncio.run,
                                                transformer.transform_to_schema(
                                                    response_text=result_text,
                                                    schema=schema,
                                                    source_agent_name=agent_cfg.name
                                                )
                                            )
                                            structured_data = future.result(timeout=10)
                                    else:
                                        structured_data = asyncio.run(transformer.transform_to_schema(
                                            response_text=result_text,
                                            schema=schema,
                                            source_agent_name=agent_cfg.name
                                        ))
                                    logger.info(f"✅ Converted to structured for CEL: {structured_data}")
                                except Exception as e:
                                    logger.error(f"❌ Schema transformation failed: {e}")
                                    logger.exception("Transformation error:")
                            
                            # Build CEL evaluation context with both user query and agent response
                            cel_context = {
                                # "message": structured_data if structured_data else result_text,
                                # "output": structured_data if structured_data else result_text,
                                # "user_query": user_query,
                                # "query": user_query,
                                # "state": state,
                                "message":{ "output": structured_data if structured_data else result_text }
                            }
                            
                            logger.info(f"🎯 CEL context keys: {list(cel_context.keys())}")
                            logger.info(f"🎯 CEL context['message']: {cel_context['message']}")
                            logger.info(f"🎯 CEL context['user_query']: {cel_context.get('user_query', 'N/A')}")
                            
                            # Evaluate CEL condition
                            result = edge_obj.evaluate_condition(cel_context)
                            logger.info(f"✅ CEL '{cel_expression}' evaluated to: {result}")
                            return result
                            
                        except Exception as e:
                            logger.error(f"❌ Condition evaluation error: {e}")
                            logger.exception("Full error:")
                            return True  # Default to True on error
                    
                    return condition_lambda
                
                condition_fn = make_condition_lambda(edge.condition, agent_config, edge)
            
            # Add edge to workflow using actual agent objects (not strings!)
            # WorkflowBuilder.add_edge requires Executor or AgentProtocol instances
            if condition_fn:
                builder.add_edge(source=from_agent, target=to_agent, condition=condition_fn)  # type: ignore
                logger.info(f"Added conditional edge: {from_node_name} -> {to_node_name} (condition: {edge.condition})")
            else:
                builder.add_edge(source=from_agent, target=to_agent)  # type: ignore
                logger.info(f"Added unconditional edge: {from_node_name} -> {to_node_name}")
        
        # Build and return workflow
        workflow_obj = builder.build()
        logger.info(f"Successfully built native workflow with Agent Framework")
        return workflow_obj
    
    def _identify_terminal_nodes(self, workflow: WorkflowDefinition) -> List[str]:
        """
        Identify terminal nodes in the workflow (nodes with no outgoing edges).
        These are the final nodes whose output should be returned as the workflow result.
        
        Args:
            workflow: Workflow definition with nodes and edges
            
        Returns:
            List[str]: List of terminal node names
        """
        nodes = workflow.execution.nodes or []
        edges = workflow.execution.edges or []
        
        if not nodes:
            logger.warning("No nodes found in workflow")
            return []
        
        # Get all node names
        all_node_names = {node.name for node in nodes}
        
        # Get all nodes that have outgoing edges (source nodes)
        source_nodes = set()
        for edge in edges:
            from_node = getattr(edge, 'from', getattr(edge, 'from_agent', None))
            if from_node:
                source_nodes.add(from_node)
        
        # Terminal nodes are those NOT in source_nodes (no outgoing edges)
        terminal_nodes = list(all_node_names - source_nodes)
        
        if not terminal_nodes:
            # If no terminal nodes found (circular graph?), use all nodes
            logger.warning("No terminal nodes identified, using all nodes")
            terminal_nodes = list(all_node_names)
        
        return terminal_nodes
    
    async def _execute_with_complex_workflow(self, agents: Dict[str, BaseAgent], 
                                            input_data: str, workflow: WorkflowDefinition,
                                            streaming_callback=None) -> List[ChatMessage]:
        """
        Execute complex workflows with branching, parallel, and conditional routing using Agent Framework native workflow execution.
        
        Uses Agent Framework's WorkflowBuilder to create a workflow with:
        - Conditional edges (branching based on CEL expressions)
        - Parallel execution (fan-out to multiple agents)
        - Sequential chains (following edge priorities)
        - Fan-in (merging results from parallel branches)
        - Streaming support for terminal nodes
        
        Uses streaming execution (run_stream) to capture all workflow events in real-time.
        Only returns output from terminal nodes (nodes with no outgoing edges).
        
        Args:
            agents: Dictionary of created agents
            input_data: Input data for the workflow
            workflow: Workflow definition with nodes and edges
            streaming_callback: Optional callback for streaming chunks from terminal nodes
            
        Returns:
            List[ChatMessage]: Final results from terminal node execution
        """
        start_time = time.time()
        logger.info(f"Executing complex workflow '{workflow.name}' using Agent Framework native execution with streaming")
        
        try:
            # Identify terminal nodes (nodes with no outgoing edges)
            terminal_node_names = self._identify_terminal_nodes(workflow)
            logger.info(f"Identified {len(terminal_node_names)} terminal node(s): {terminal_node_names}")
            
            # Build Agent Framework native workflow
            native_workflow = self._build_native_workflow(agents, workflow)
            
            # Execute workflow using Agent Framework's run_stream() to get streaming events
            logger.info("Executing workflow with Agent Framework streaming...")
            result_messages: List[ChatMessage] = []
            all_agent_executions: Dict[str, List[ChatMessage]] = {}  # Track all agent outputs
            
            # Stream events and collect WorkflowOutputEvent and final messages
            # Track ALL updates per executor to capture complete agent output
            executor_updates: Dict[str, List[Any]] = {}
            
            async for event in native_workflow.run_stream(input_data):
                if hasattr(event, '__class__'):
                    event_name = event.__class__.__name__
                    logger.info(f"Complex workflow event: {event_name}")
                    
                    # Extract data from WorkflowOutputEvent
                    if event_name == 'WorkflowOutputEvent':
                        if hasattr(event, 'data') and event.data:
                            logger.info(f"WorkflowOutputEvent data type: {type(event.data)}")
                            
                            # Convert output data to ChatMessage
                            if isinstance(event.data, ChatMessage):
                                result_messages.append(event.data)
                                if hasattr(event.data, 'text'):
                                    logger.info(f"Output message: {event.data.text[:100]}...")
                            elif isinstance(event.data, list):
                                # List of messages
                                for msg in event.data:
                                    if isinstance(msg, ChatMessage):
                                        result_messages.append(msg)
                                    else:
                                        result_messages.append(ChatMessage(
                                            role=Role.ASSISTANT,
                                            text=str(msg)
                                        ))
                            else:
                                # Convert other types to ChatMessage
                                result_messages.append(ChatMessage(
                                    role=Role.ASSISTANT,
                                    text=str(event.data)
                                ))
                                logger.info(f"Output (converted): {str(event.data)[:100]}...")
                    
                    # Capture ALL AgentRunUpdateEvent - these contain the streaming content
                    elif event_name == 'AgentRunUpdateEvent':
                        executor_id = getattr(event, 'executor_id', 'unknown')
                        # Store ALL updates for this executor (not just the last one)
                        if executor_id not in executor_updates:
                            executor_updates[executor_id] = []
                        executor_updates[executor_id].append(event)
                    
                    # On ExecutorCompletedEvent, extract and combine ALL messages from updates
                    elif event_name == 'ExecutorCompletedEvent':
                        executor_id = getattr(event, 'executor_id', 'unknown')
                        
                        # Get ALL update events for this executor
                        if executor_id in executor_updates:
                            updates = executor_updates[executor_id]
                            logger.info(f"Processing {len(updates)} update events for executor '{executor_id}'")
                            
                            # Extract message from the LAST update event (contains full conversation)
                            if updates:
                                last_update = updates[-1]
                                message_text = ""
                                
                                # Extract message from the update event data
                                if hasattr(last_update, 'data') and last_update.data:
                                    event_data = last_update.data
                                    
                                    # Check full_conversation first - this has the complete interaction
                                    if hasattr(event_data, 'full_conversation') and event_data.full_conversation:
                                        conv = event_data.full_conversation
                                        logger.info(f"Found full_conversation with {len(conv)} messages")
                                        
                                        # Extract ALL assistant messages (skip user messages)
                                        assistant_messages = []
                                        for msg in conv:
                                            if hasattr(msg, 'role') and msg.role == Role.ASSISTANT:
                                                msg_text = msg.text if hasattr(msg, 'text') else str(msg)
                                                if msg_text:
                                                    assistant_messages.append(msg_text)
                                                    logger.info(f"  Assistant message: {msg_text[:100]}...")
                                        
                                        # Combine all assistant messages
                                        if assistant_messages:
                                            message_text = "\n\n".join(assistant_messages)
                                    
                                    # Fallback: check agent_run_response
                                    if not message_text and hasattr(event_data, 'agent_run_response') and event_data.agent_run_response:
                                        agent_response = event_data.agent_run_response
                                        
                                        if hasattr(agent_response, 'response') and hasattr(agent_response.response, 'text'):
                                            message_text = agent_response.response.text
                                        elif hasattr(agent_response, 'value') and hasattr(agent_response.value, 'text'):
                                            message_text = agent_response.value.text
                                        elif hasattr(agent_response, 'response'):
                                            message_text = str(agent_response.response)
                                    
                                    # Last resort
                                    if not message_text and event_data:
                                        message_text = str(event_data)
                                
                                if message_text:
                                    logger.info(f"ExecutorCompletedEvent '{executor_id}': extracted {len(message_text)} chars")
                                    logger.info(f"Message preview: {message_text[:300]}...")
                                    
                                    # Store execution by executor_id
                                    if executor_id not in all_agent_executions:
                                        all_agent_executions[executor_id] = []
                                    
                                    all_agent_executions[executor_id].append(ChatMessage(
                                        role=Role.ASSISTANT,
                                        text=message_text
                                    ))
                                else:
                                    logger.warning(f"Could not extract message text from ExecutorCompletedEvent (executor: {executor_id})")
                        else:
                            logger.warning(f"No update events found for executor '{executor_id}'")
                    
                    # Log completion
                    elif event_name == 'WorkflowStatusEvent':
                        if hasattr(event, 'state'):
                            logger.info(f"Workflow state: {event}")
            
            execution_time = time.time() - start_time
            logger.info(f"Complex workflow streaming completed in {execution_time:.2f}s")
            
            # Filter results to only include terminal node outputs
            terminal_messages: List[ChatMessage] = []
            
            # If we have WorkflowOutputEvent, use those (they're already filtered)
            if result_messages:
                terminal_messages = result_messages
                logger.info(f"Using {len(terminal_messages)} messages from WorkflowOutputEvent")
            else:
                # Otherwise, extract from terminal nodes only
                logger.info(f"Filtering agent executions to terminal nodes only")
                logger.info(f"Available executor_ids in all_agent_executions: {list(all_agent_executions.keys())}")
                logger.info(f"Looking for terminal nodes: {terminal_node_names}")
                
                for terminal_node in terminal_node_names:
                    if terminal_node in all_agent_executions:
                        terminal_messages.extend(all_agent_executions[terminal_node])
                        logger.info(f"Terminal node '{terminal_node}': {len(all_agent_executions[terminal_node])} messages")
                    else:
                        logger.warning(f"Terminal node '{terminal_node}' not found in agent executions")
                
                # If terminal filtering didn't work, use all agent executions
                if not terminal_messages and all_agent_executions:
                    logger.warning("No terminal node messages found, using ALL agent execution messages")
                    for executor_id, messages in all_agent_executions.items():
                        terminal_messages.extend(messages)
                        logger.info(f"Including messages from executor '{executor_id}': {len(messages)} messages")
            
            logger.info(f"Returning {len(terminal_messages)} messages from terminal nodes")
            
            # Record execution results for terminal agents only
            actual_result_text = ""
            if terminal_messages and len(terminal_messages) > 0:
                # Use the last message as the final result
                final_msg = terminal_messages[-1]
                if hasattr(final_msg, 'text') and final_msg.text:
                    actual_result_text = final_msg.text
                else:
                    actual_result_text = str(final_msg)
            
            # Record results for terminal node execution
            terminal_agent_configs = [
                agent_config for agent_config in workflow.agents 
                if any(node.agent_ref == agent_config.id and node.name in terminal_node_names 
                       for node in (workflow.execution.nodes or []))
            ]
            
            for agent_config in terminal_agent_configs:
                self.execution_results.append(AgentExecutionResult(
                    agent_id=agent_config.id,
                    agent_name=agent_config.name,
                    task_id=agent_config.id,
                    status="success",
                    result=actual_result_text,
                    execution_time=execution_time / max(len(terminal_agent_configs), 1),
                    metadata={
                        "execution_method": "ComplexWorkflow_Streaming",
                        "workflow_name": workflow.name,
                        "agent_description": getattr(agent_config, 'description', f'Agent {agent_config.id}'),
                        "total_messages": len(terminal_messages),
                        "is_terminal_node": True
                    }
                ))
            
            return terminal_messages if terminal_messages else [
                ChatMessage(role=Role.ASSISTANT, text=f"Workflow '{workflow.name}' completed")
            ]
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Complex workflow execution error: {str(e)}"
            logger.error(error_msg)
            logger.exception("Full error trace:")
            
            # Record error for all agents
            for agent_config in workflow.agents:
                self.execution_results.append(AgentExecutionResult(
                    agent_id=agent_config.id,
                    agent_name=agent_config.name,
                    task_id=agent_config.id,
                    status="failed",
                    error=str(e),
                    execution_time=execution_time,
                    metadata={
                        "execution_method": "ComplexWorkflow_Streaming",
                        "workflow_name": workflow.name,
                        "exception_type": type(e).__name__
                    }
                ))
            
            return [ChatMessage(role=Role.ASSISTANT, text=error_msg)]
    
    async def _execute_with_complex_workflow_stream(self, agents: Dict[str, BaseAgent], 
                                                    input_data: str, workflow: WorkflowDefinition):
        """Stream execution of complex workflows, yielding messages as they arrive in real-time"""
        from typing import AsyncIterator
        
        start_time = time.time()
        logger.info(f"🚀 Streaming complex workflow '{workflow.name}' execution")
        
        try:
            # Identify terminal nodes
            terminal_node_names = self._identify_terminal_nodes(workflow)
            logger.info(f"Terminal nodes for streaming: {terminal_node_names}")
            
            # Build Agent Framework native workflow
            native_workflow = self._build_native_workflow(agents, workflow)
            
            # Track updates per executor to extract complete messages
            executor_updates: Dict[str, List[Any]] = {}
            yielded_executors = set()  # Track which executors we've already yielded
            
            # Stream events and yield messages in real-time
            async for event in native_workflow.run_stream(input_data):
                if hasattr(event, '__class__'):
                    event_name = event.__class__.__name__
                    logger.info(f"📡 Stream event: {event_name}")  # Log ALL events
                    
                    # WorkflowOutputEvent - yield immediately
                    if event_name == 'WorkflowOutputEvent':
                        if hasattr(event, 'data') and event.data:
                            logger.info(f"📤 Streaming WorkflowOutputEvent")
                            if isinstance(event.data, ChatMessage):
                                yield event.data
                            elif isinstance(event.data, list):
                                for msg in event.data:
                                    if isinstance(msg, ChatMessage):
                                        yield msg
                                    else:
                                        yield ChatMessage(role=Role.ASSISTANT, text=str(msg))
                            else:
                                yield ChatMessage(role=Role.ASSISTANT, text=str(event.data))
                    
                    # Stream AgentRunUpdateEvent in real-time (token by token)
                    elif event_name == 'AgentRunUpdateEvent':
                        executor_id = getattr(event, 'executor_id', 'unknown')
                        
                        # Track updates for final message extraction
                        if executor_id not in executor_updates:
                            executor_updates[executor_id] = []
                        executor_updates[executor_id].append(event)
                        
                        # Check if this is from a terminal node - if so, stream immediately!
                        if executor_id in terminal_node_names:
                            # Extract and yield incremental token/chunk
                            if hasattr(event, 'data') and event.data:
                                token_text = None
                                
                                # Try to extract text from the update event
                                if hasattr(event.data, 'text'):
                                    token_text = event.data.text
                                elif isinstance(event.data, str):
                                    token_text = event.data
                                elif hasattr(event.data, 'agent_run_response'):
                                    # Extract from agent run response
                                    agent_response = event.data.agent_run_response
                                    if hasattr(agent_response, 'response') and hasattr(agent_response.response, 'text'):
                                        token_text = agent_response.response.text
                                
                                if token_text:
                                    logger.info(f"🌊 Streaming token from '{executor_id}': {len(token_text)} chars")
                                    yield ChatMessage(role=Role.ASSISTANT, text=token_text)
                        else:
                            logger.info(f"📝 Captured update for executor '{executor_id}' (total: {len(executor_updates[executor_id])})")
                    
                    # On ExecutorCompletedEvent, just log (tokens already streamed from AgentRunUpdateEvent)
                    elif event_name == 'ExecutorCompletedEvent':
                        executor_id = getattr(event, 'executor_id', 'unknown')
                        logger.info(f"✅ Executor '{executor_id}' completed")
                        
                        # Mark as yielded (we already streamed tokens from AgentRunUpdateEvent)
                        if executor_id in terminal_node_names:
                            yielded_executors.add(executor_id)
                            logger.info(f"🎯 Terminal node '{executor_id}' completed (tokens already streamed)")
            
            execution_time = time.time() - start_time
            logger.info(f"✅ Streaming completed in {execution_time:.2f}s")
                
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Streaming error: {str(e)}"
            logger.error(error_msg)
            logger.exception("Full trace:")
            yield ChatMessage(role=Role.ASSISTANT, text=error_msg)
    

class DynamicOrchestrator:
    """
    Main orchestrator class that behaves like an A2A agent
    Dynamically creates workflows from YAML/JSON definitions
    """
    
    def __init__(self, input_facade: Optional[WorkflowInputFacade] = None):
        self.agent_factory = AgentFactory()
        self.workflow_executor = WorkflowExecutor(self.agent_factory)
        self.workflows: Dict[str, WorkflowDefinition] = {}
        
        # Initialize workflow input facade
        self.input_facade = input_facade or WorkflowInputFacade()
        
        # Initialize response summarizer
        self.response_summarizer = ResponseSummarizer(self.agent_factory)
        
        # Log configuration on initialization
        logger.info("DynamicOrchestrator initialized")
    

    
    async def process_orchestration_request(self, request: OrchestrationRequest,
                                           streaming_callback=None) -> OrchestrationResponse:
        """Process an orchestration request with optional streaming support
        
        Args:
            request: Orchestration request
            streaming_callback: Optional async callback for streaming chunks from terminal nodes
        """
        workflow_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            # Load workflow from environment variables (using new WorkflowDesigner)
            workflow = WorkflowDesigner.load_from_env()

            
            # Store workflow
            self.workflows[workflow_id] = workflow
            
            # Extract input data using the facade pattern
            input_result = self.input_facade.extract_input_data(workflow, request.context or {})
            input_data = input_result["input_data"]
            
            # Log input source information
            logger.info(f"Input extracted from source: {input_result['source_type']} ({input_result['source_class']})")
            logger.debug(f"Input data preview: {input_data[:200]}{'...' if len(input_data) > 200 else ''}")
            
            # Execute workflow with streaming callback
            result_messages = await self.workflow_executor.execute_workflow(
                workflow, input_data, streaming_callback
            )
            
            # For streaming workflows, return raw terminal node responses instead of summary
            if streaming_callback is not None:
                # If streaming was used, extract text from result_messages directly
                # These are the actual terminal node responses that were streamed
                if result_messages:
                    final_result = "\n\n".join(
                        msg.text if hasattr(msg, 'text') else str(msg)
                        for msg in result_messages
                    )
                else:
                    final_result = f"Workflow '{workflow.name}' completed successfully"
            else:
                # For non-streaming workflows, use response summarizer
                final_result = await self.response_summarizer.summarize_responses(result_messages)
            
            execution_time = time.time() - start_time
            
            return OrchestrationResponse(
                workflow_id=workflow_id,
                status="success",
                result=final_result,
                execution_time=execution_time,
                agent_results=[result.dict() for result in self.workflow_executor.execution_results],
                errors=[],
                metadata={
                    "workflow_name": workflow.name,
                    "workflow_version": workflow.version,
                    "agents_count": len(workflow.agents),
                    "tasks_count": len(workflow.tasks) if workflow.tasks else 0,
                    "input_source": input_result["source_type"],
                    "input_source_class": input_result["source_class"],
                    "input_metadata": input_result["metadata"]
                }
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.exception(f"Orchestration failed for workflow {workflow_id}: {e}")
            return OrchestrationResponse(
                workflow_id=workflow_id,
                status="failed",
                result="",
                execution_time=execution_time,
                agent_results=[],
                errors=[str(e)],
                metadata={}
            )
    
    async def execute_workflow_with_input(self, user_input: str,
                                         streaming_callback=None) -> OrchestrationResponse:
        """Convenience method to execute workflow with user input (loads from environment)
        
        Args:
            user_input: User input text
            streaming_callback: Optional async callback for streaming chunks from terminal nodes
        """
        request = OrchestrationRequest(
            workflow_definition=None,  # Will load from environment variables
            context={"user_input": user_input}
        )
        return await self.process_orchestration_request(request)
    
    async def execute_workflow_with_input_stream(self, user_input: str):
        """Stream workflow execution with user input (loads from environment)"""
        workflow_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            # Load workflow from environment variables
            workflow = WorkflowDesigner.load_from_env()
            
            # Store workflow
            self.workflows[workflow_id] = workflow
            
            # Extract input data using the facade pattern
            input_result = self.input_facade.extract_input_data(workflow, {"user_input": user_input})
            input_data = input_result["input_data"]
            
            # Log input source information
            logger.info(f"Streaming input from source: {input_result['source_type']} ({input_result['source_class']})")
            logger.debug(f"Input data preview: {input_data[:200]}{'...' if len(input_data) > 200 else ''}")
            
            # Stream workflow execution
            async for message in self.workflow_executor.execute_workflow_stream(workflow, input_data):
                yield message
            
            execution_time = time.time() - start_time
            logger.info(f"Streaming workflow completed in {execution_time:.2f}s")
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.exception(f"Streaming orchestration failed for workflow {workflow_id}: {e}")
            yield ChatMessage(
                role=Role.ASSISTANT,
                text=f"Error: {str(e)}"
            )
    