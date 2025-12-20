"""
Unit tests for schema transformer
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock
from server.schema_transformer import SchemaTransformer, get_schema_transformer
from server.agent_factory import AgentFactory


class TestSchemaTransformer:
    """Tests for SchemaTransformer class"""
    
    def test_initialization(self, mock_azure_client):
        """Test schema transformer initialization"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        assert transformer.agent_factory == factory
        assert len(transformer._transformation_agents) == 0
    
    @pytest.mark.asyncio
    async def test_transform_already_valid_json(self, mock_azure_client):
        """Test transformation when response is already valid JSON"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        schema = {
            "schema": {
                "type": "object",
                "properties": {
                    "result": {"type": "string"}
                }
            }
        }
        
        response_text = json.dumps({"result": "test value"})
        
        result = await transformer.transform_to_schema(
            response_text=response_text,
            schema=schema,
            source_agent_name="test-agent"
        )
        
        assert result is not None
        assert result["result"] == "test value"
    
    @pytest.mark.asyncio
    async def test_transform_empty_response(self, mock_azure_client):
        """Test transformation with empty response"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        result = await transformer.transform_to_schema(
            response_text="",
            schema={},
            source_agent_name="test-agent"
        )
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_transformer_agent_caching(self, mock_azure_client):
        """Test that transformer agents are cached per source agent"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        schema = {"schema": {"type": "object"}}
        
        mock_agent = Mock()
        mock_azure_client.create_agent.return_value = mock_agent
        
        agent1 = await transformer._get_transformer_agent("agent1", schema)
        agent2 = await transformer._get_transformer_agent("agent1", schema)
        
        assert agent1 is agent2
        assert "agent1" in transformer._transformation_agents
    
    def test_generate_instructions(self, mock_azure_client):
        """Test instruction generation from schema"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        schema = {
            "schema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "User name"},
                    "age": {"type": "number", "minimum": 0, "maximum": 120}
                },
                "required": ["name"]
            }
        }
        
        instructions = transformer._generate_instructions(schema)
        
        assert "name" in instructions
        assert "age" in instructions
        assert "REQUIRED" in instructions
        assert "optional" in instructions
    
    def test_validate_schema_success(self, mock_azure_client):
        """Test schema validation with valid data"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        data = {"name": "John", "age": 30}
        schema = {
            "schema": {
                "required": ["name"]
            }
        }
        
        result = transformer._validate_schema(data, schema)
        assert result is True
    
    def test_validate_schema_missing_required(self, mock_azure_client):
        """Test schema validation with missing required field"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        data = {"age": 30}
        schema = {
            "schema": {
                "required": ["name"]
            }
        }
        
        result = transformer._validate_schema(data, schema)
        assert result is False
    
    def test_extract_json_from_text(self, mock_azure_client):
        """Test extracting JSON from text with extra content"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        text = 'Here is the result: {"status": "success", "value": 42} - end'
        
        result = transformer._extract_json_from_text(text)
        
        assert result is not None
        assert result["status"] == "success"
        assert result["value"] == 42
    
    def test_create_fallback_structure(self, mock_azure_client):
        """Test creating fallback structure for failed transformation"""
        factory = AgentFactory(azure_client=mock_azure_client)
        transformer = SchemaTransformer(factory)
        
        schema = {
            "schema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "count": {"type": "number"}
                },
                "required": ["name", "count"]
            }
        }
        
        result = transformer._create_fallback_structure("Failed text", schema)
        
        assert result["_transformation_failed"] is True
        assert "name" in result
        assert "count" in result
        assert result["name"] == ""
        assert result["count"] == 0


class TestGetSchemaTransformer:
    """Tests for get_schema_transformer singleton function"""
    
    def test_requires_agent_factory_first_call(self):
        """Test that first call requires agent_factory"""
        with pytest.raises(ValueError, match="agent_factory is required"):
            get_schema_transformer()
    
    def test_returns_singleton(self, mock_azure_client):
        """Test that function returns singleton instance"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        from server import schema_transformer
        schema_transformer._transformer = None
        
        transformer1 = get_schema_transformer(factory)
        transformer2 = get_schema_transformer()
        
        assert transformer1 is transformer2
