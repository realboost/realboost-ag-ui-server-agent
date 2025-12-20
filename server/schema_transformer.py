# schema_transformer.py
"""
Schema Transformer: Converts unstructured agent responses to structured JSON objects.
Uses a local LLM agent to intelligently transform text based on JSON Schema definitions.
"""

import json
import logging
from typing import Dict, Any, Optional, TYPE_CHECKING

from agent_framework import ChatAgent, BaseAgent

from .config import get_config
from .orchestrator_models import AgentConfig, AgentType

if TYPE_CHECKING:
    from .agent_factory import AgentFactory

logger = logging.getLogger(__name__)


class SchemaTransformer:
    """
    Transforms unstructured text responses into structured JSON objects.
    Uses an LLM agent to extract and structure data according to JSON Schema.
    """
    
    def __init__(self, agent_factory: 'AgentFactory'):
        """Initialize transformer with agent factory"""
        self.config = get_config()
        self.agent_factory = agent_factory
        self._transformation_agents: Dict[str, BaseAgent] = {}
    
    async def transform_to_schema(
        self,
        response_text: str,
        schema: Dict[str, Any],
        source_agent_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        Transform unstructured response text to structured JSON based on schema.
        
        Args:
            response_text: Raw text response from agent
            schema: JSON Schema definition from AGENT_LIST.response.schema
            source_agent_name: Name of agent that produced the response
            
        Returns:
            Structured JSON object matching schema, or None if transformation fails
        """
        if not response_text or not schema:
            logger.warning(f"Empty response or schema for {source_agent_name}")
            return None
        
        try:
            # First, try direct JSON parsing (agent may have returned JSON already)
            try:
                parsed = json.loads(response_text)
                if self._validate_schema(parsed, schema):
                    logger.info(f"✓ {source_agent_name} response is already valid JSON")
                    return parsed
                else:
                    logger.debug(f"{source_agent_name} response is JSON but doesn't match schema")
            except json.JSONDecodeError as e:
                logger.debug(f"{source_agent_name} response is text, will transform to schema. Error: {e}")
            
            # Use LLM agent to transform text → structured JSON
            transformer_agent = await self._get_transformer_agent(source_agent_name, schema)
            
            # Create transformation prompt
            prompt = self._create_transformation_prompt(response_text, schema)
            
            # Execute transformation
            logger.info(f"Transforming {source_agent_name} response using LLM...")
            
            # Try to invoke the transformer agent using available methods
            result = None
            if hasattr(transformer_agent, 'run') and callable(getattr(transformer_agent, 'run')):
                result = await getattr(transformer_agent, 'run')(prompt)
            elif hasattr(transformer_agent, 'invoke') and callable(getattr(transformer_agent, 'invoke')):
                result = await getattr(transformer_agent, 'invoke')(prompt)
            else:
                raise AttributeError(f"Transformer agent does not have run() or invoke() method")
            
            # Extract result text
            result_text = self._extract_result_text(result)
            
            # Parse JSON from result
            try:
                structured = json.loads(result_text)
                logger.info(f"✓ Successfully transformed {source_agent_name} response to structured JSON")
                return structured
            except json.JSONDecodeError as e:
                # Try to extract JSON from text (may have extra text)
                logger.warning(f"Initial JSON parse failed for {source_agent_name}: {e}")
                structured = self._extract_json_from_text(result_text)
                if structured:
                    logger.info(f"✓ Extracted JSON from {source_agent_name} transformation result")
                    return structured
                
                logger.error(f"Transformation result is not valid JSON for {source_agent_name}")
                logger.debug(f"Raw output: {result_text[:500]}")
                return self._create_fallback_structure(response_text, schema)
        
        except Exception as e:
            logger.exception(f"Error transforming {source_agent_name} response: {e}")
            return self._create_fallback_structure(response_text, schema)
    
    async def _get_transformer_agent(
        self,
        source_agent_name: str,
        schema: Dict[str, Any]
    ) -> BaseAgent:
        """
        Get or create a transformer agent (cached per source agent).
        
        Args:
            source_agent_name: Name of source agent
            schema: JSON Schema definition
            
        Returns:
            BaseAgent configured for transformation
        """
        if source_agent_name not in self._transformation_agents:
            # Create instructions for transformation
            instructions = self._generate_instructions(schema)
            
            # Create transformer agent config
            transformer_config = AgentConfig(
                id=f"transformer_{source_agent_name}",
                name=f"Transformer_{source_agent_name}",
                type=AgentType.LOCAL_AGENT,
                instructions=instructions,
                description=f"Schema transformer for {source_agent_name}",
                url="",  # Not needed for local agent
                timeout=30,
                retry_count=1
            )
            
            # Use agent factory to create the agent
            agent = await self.agent_factory._create_local_agent(transformer_config)
            
            self._transformation_agents[source_agent_name] = agent
            logger.debug(f"Created transformer agent for {source_agent_name}")
        
        return self._transformation_agents[source_agent_name]
    
    def _generate_instructions(self, schema: Dict[str, Any]) -> str:
        """Generate instructions for the transformer agent based on schema"""
        instructions = [
            "You are a data extraction specialist. Extract structured information from text.",
            "",
            "CRITICAL RULES:",
            "1. Output ONLY valid JSON - no explanations, no markdown, no code blocks",
            "2. Extract all information matching the schema fields",
            "3. Use null for missing optional fields",
            "4. Preserve exact data types (string, number, boolean, object, array)",
            "5. Follow all field constraints (enums, ranges, required fields)",
            "6. Read field descriptions carefully - they provide extraction logic",
            "7. For boolean fields, interpret natural language based on the field description",
            "",
            "TARGET SCHEMA:",
        ]
        
        # Add schema details
        if 'schema' in schema:
            schema_def = schema['schema']
            properties = schema_def.get('properties', {})
            required = schema_def.get('required', [])
            
            instructions.append(f"Required fields: {', '.join(required) if required else 'none'}")
            instructions.append("")
            instructions.append("FIELDS:")
            
            for field, spec in properties.items():
                field_type = spec.get('type', 'any')
                desc = spec.get('description', '')
                req = 'REQUIRED' if field in required else 'optional'
                
                instructions.append(f"  • {field} ({field_type}) [{req}]")
                if desc:
                    instructions.append(f"    {desc}")
                
                # Add constraints
                if 'enum' in spec:
                    instructions.append(f"    Allowed: {', '.join(map(str, spec['enum']))}")
                if 'minimum' in spec or 'maximum' in spec:
                    min_v = spec.get('minimum', '-∞')
                    max_v = spec.get('maximum', '∞')
                    instructions.append(f"    Range: {min_v} to {max_v}")
        
        instructions.extend([
            "",
            "Output the JSON object only, nothing else."
        ])
        
        return "\n".join(instructions)
    
    def _create_transformation_prompt(
        self,
        response_text: str,
        schema: Dict[str, Any]
    ) -> str:
        """Create prompt for transformation"""
        return f"""Extract structured data from this text:

INPUT TEXT:
{response_text}

SCHEMA:
{json.dumps(schema, indent=2)}

Output the JSON object:"""
    
    def _extract_result_text(self, result: Any) -> str:
        """Extract text from agent result"""
        if hasattr(result, 'text'):
            return result.text
        elif hasattr(result, 'contents') and result.contents:
            if hasattr(result.contents[0], 'text'):
                return result.contents[0].text
            return str(result.contents[0])
        return str(result)
    
    def _extract_json_from_text(self, text: str) -> Optional[Dict[str, Any]]:
        """Try to extract JSON object from text with extra content"""
        try:
            start = text.find('{')
            end = text.rfind('}')
            if start >= 0 and end > start:
                json_str = text[start:end+1]
                return json.loads(json_str)
        except Exception as e:
            logger = logging.getLogger(__name__)
            logger.exception(f"Failed to extract JSON from text: {e}")
        return None
    
    def _validate_schema(self, data: Dict[str, Any], schema: Dict[str, Any]) -> bool:
        """Basic schema validation"""
        if 'schema' not in schema:
            return True
        
        schema_def = schema['schema']
        required = schema_def.get('required', [])
        
        # Check required fields
        for field in required:
            if field not in data:
                return False
        
        return True
    
    def _create_fallback_structure(
        self,
        response_text: str,
        schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create fallback structure with defaults"""
        fallback = {
            "_transformation_failed": True,
            "_original_text": response_text[:500]
        }
        
        # Add default values for required fields
        if 'schema' in schema:
            schema_def = schema['schema']
            properties = schema_def.get('properties', {})
            required = schema_def.get('required', [])
            
            for field in required:
                if field in properties:
                    field_type = properties[field].get('type', 'string')
                    if field_type == 'string':
                        fallback[field] = ""
                    elif field_type == 'number':
                        fallback[field] = 0
                    elif field_type == 'boolean':
                        fallback[field] = False
                    elif field_type == 'object':
                        fallback[field] = {}
                    elif field_type == 'array':
                        fallback[field] = []
        
        return fallback


# Singleton instance
_transformer: Optional[SchemaTransformer] = None


def get_schema_transformer(agent_factory: Optional['AgentFactory'] = None) -> SchemaTransformer:
    """
    Get singleton transformer instance.
    
    Args:
        agent_factory: AgentFactory instance (required on first call)
    
    Returns:
        SchemaTransformer singleton instance
    """
    global _transformer
    if _transformer is None:
        if agent_factory is None:
            raise ValueError("agent_factory is required for first initialization of schema transformer")
        _transformer = SchemaTransformer(agent_factory)
    return _transformer
