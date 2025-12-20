"""
Unit tests for agent factory
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from agent_framework.azure import AzureOpenAIChatClient
from server.agent_factory import AgentFactory
from server.orchestrator_models import AgentConfig, AgentType


class TestAgentFactory:
    """Tests for AgentFactory class"""
    
    def test_initialization_with_client(self, mock_azure_client):
        """Test factory initialization with provided client"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        assert factory.azure_client == mock_azure_client
    
    @patch('server.agent_factory.config')
    @patch('server.agent_factory.AzureOpenAIChatClient')
    def test_initialization_creates_client(self, mock_client_class, mock_config):
        """Test factory creates Azure client if not provided"""
        mock_config.get_azure_openai_client_config.return_value = {
            "endpoint": "https://test.openai.azure.com",
            "api_key": "test-key",
            "api_version": "2024-02-01",
            "deployment_name": "gpt-4",
            "model": "gpt-4",
            "max_tokens": 4000,
            "temperature": 0.7
        }
        mock_client_class.return_value = Mock()
        
        factory = AgentFactory()
        mock_client_class.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_local_agent(self, mock_azure_client):
        """Test creating a local agent"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        config = AgentConfig(
            id="local-agent",
            name="Local Agent",
            type=AgentType.LOCAL_AGENT,
            instructions="You are helpful"
        )
        
        mock_agent = Mock()
        mock_azure_client.create_agent = Mock(return_value=mock_agent)
        
        agent = await factory._create_local_agent(config)
        
        mock_azure_client.create_agent.assert_called_once()
        assert agent == mock_agent
    
    @pytest.mark.asyncio
    async def test_create_agent_local(self, mock_azure_client):
        """Test create_agent dispatches to local agent creation"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        config = AgentConfig(
            id="test-agent",
            name="Test Agent",
            type=AgentType.LOCAL_AGENT,
            instructions="Test instructions"
        )
        
        mock_agent = Mock()
        mock_azure_client.create_agent = Mock(return_value=mock_agent)
        
        agent = await factory.create_agent(config)
        
        assert agent == mock_agent
    
    @pytest.mark.asyncio
    async def test_create_agent_unsupported_type(self, mock_azure_client):
        """Test create_agent raises error for unsupported type"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        with pytest.raises(ValueError, match="Unsupported agent type"):
            await factory.create_agent(Mock(type="INVALID_TYPE"))
    
    @pytest.mark.asyncio
    async def test_cleanup(self, mock_azure_client):
        """Test cleanup closes HTTP client"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        mock_http_client = AsyncMock()
        factory._shared_http_client = mock_http_client
        
        await factory.cleanup()
        
        mock_http_client.aclose.assert_called_once()
        assert factory._shared_http_client is None
    
    def test_get_or_create_shared_http_client(self, mock_azure_client):
        """Test shared HTTP client creation"""
        factory = AgentFactory(azure_client=mock_azure_client)
        
        client1 = factory._get_or_create_shared_http_client()
        client2 = factory._get_or_create_shared_http_client()
        
        assert client1 is client2
        assert factory._shared_http_client is not None
    
    @patch('server.agent_factory.config')
    def test_create_azure_client_without_credentials(self, mock_config):
        """Test Azure client creation returns None when credentials are missing"""
        mock_config.get_azure_openai_client_config.return_value = {
            "endpoint": "",
            "api_key": "",
            "api_version": "2024-02-01",
            "deployment_name": "gpt-4",
            "model": "gpt-4",
            "max_tokens": 4000,
            "temperature": 0.7
        }
        
        factory = AgentFactory()
        
        assert factory.azure_client is None
    
    @patch('server.agent_factory.config')
    def test_create_azure_client_with_missing_endpoint(self, mock_config):
        """Test Azure client creation returns None when endpoint is missing"""
        mock_config.get_azure_openai_client_config.return_value = {
            "endpoint": "",
            "api_key": "test-key",
            "api_version": "2024-02-01",
            "deployment_name": "gpt-4",
            "model": "gpt-4",
            "max_tokens": 4000,
            "temperature": 0.7
        }
        
        factory = AgentFactory()
        
        assert factory.azure_client is None
    
    @patch('server.agent_factory.config')
    def test_create_azure_client_with_missing_api_key(self, mock_config):
        """Test Azure client creation returns None when API key is missing"""
        mock_config.get_azure_openai_client_config.return_value = {
            "endpoint": "https://test.openai.azure.com",
            "api_key": "",
            "api_version": "2024-02-01",
            "deployment_name": "gpt-4",
            "model": "gpt-4",
            "max_tokens": 4000,
            "temperature": 0.7
        }
        
        factory = AgentFactory()
        
        assert factory.azure_client is None
    
    @pytest.mark.asyncio
    async def test_create_local_agent_without_azure_client(self):
        """Test creating local agent raises error when Azure client is None"""
        # Use False to explicitly disable Azure client creation from environment
        factory = AgentFactory(azure_client=False)
        
        config = AgentConfig(
            id="local-agent",
            name="Local Agent",
            type=AgentType.LOCAL_AGENT,
            instructions="You are helpful"
        )
        
        with pytest.raises(RuntimeError, match="Azure OpenAI client not configured"):
            await factory._create_local_agent(config)
