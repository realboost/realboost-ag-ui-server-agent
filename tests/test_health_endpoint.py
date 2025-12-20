"""
Unit tests for health endpoint and degraded start functionality
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime
from server.a2a_server import get_health_status, health_handler, create_a2a_fastapi_app
from server.config import ArtConfig


class TestHealthEndpoint:
    """Tests for health endpoint functionality"""
    
    @patch('server.a2a_server.get_config')
    @patch('server.a2a_server.validate_configuration')
    def test_get_health_status_degraded_no_config(self, mock_validate, mock_get_config):
        """Test health status returns DEGRADED when no configuration is set"""
        mock_config = Mock()
        mock_config.version = "1.0.0"
        mock_config.environment = "test"
        mock_get_config.return_value = mock_config
        
        mock_validate.return_value = {
            'azure_openai': {
                'endpoint_configured': False,
                'api_key_configured': False,
                'deployment': 'gpt-4o'
            },
            'embedding': {
                'base_url_configured': False,
                'api_key_configured': False,
                'provider': 'azure'
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'password_configured': False
            },
            'workflow': {
                'nodes_configured': False,
                'edges_configured': False,
                'agents_configured': False
            }
        }
        
        health = get_health_status()
        
        assert health['status'] == 'DEGRADED'
        assert health['version'] == '1.0.0'
        assert health['environment'] == 'test'
        assert 'timestamp' in health
        assert 'subsystems' in health
        
        # Check subsystem statuses
        assert health['subsystems']['azure_openai']['status'] == 'DEGRADED'
        assert health['subsystems']['embedding_service']['status'] == 'DEGRADED'
        assert health['subsystems']['database']['status'] == 'DEGRADED'
        assert health['subsystems']['workflow_config']['status'] == 'DEGRADED'
    
    @patch('server.a2a_server.get_config')
    @patch('server.a2a_server.validate_configuration')
    def test_get_health_status_up_with_critical_systems(self, mock_validate, mock_get_config):
        """Test health status returns UP when critical systems are configured"""
        mock_config = Mock()
        mock_config.version = "1.0.0"
        mock_config.environment = "production"
        mock_get_config.return_value = mock_config
        
        mock_validate.return_value = {
            'azure_openai': {
                'endpoint_configured': True,
                'api_key_configured': True,
                'deployment': 'gpt-4o'
            },
            'embedding': {
                'base_url_configured': False,
                'api_key_configured': False,
                'provider': 'azure'
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'password_configured': False
            },
            'workflow': {
                'nodes_configured': True,
                'edges_configured': True,
                'agents_configured': True
            }
        }
        
        health = get_health_status()
        
        assert health['status'] == 'UP'
        assert health['subsystems']['azure_openai']['status'] == 'UP'
        assert health['subsystems']['workflow_config']['status'] == 'UP'
        # Non-critical systems can still be degraded
        assert health['subsystems']['embedding_service']['status'] == 'DEGRADED'
        assert health['subsystems']['database']['status'] == 'DEGRADED'
    
    @patch('server.a2a_server.get_config')
    @patch('server.a2a_server.validate_configuration')
    def test_get_health_status_degraded_missing_azure(self, mock_validate, mock_get_config):
        """Test health status returns DEGRADED when Azure OpenAI is missing"""
        mock_config = Mock()
        mock_config.version = "1.0.0"
        mock_config.environment = "test"
        mock_get_config.return_value = mock_config
        
        mock_validate.return_value = {
            'azure_openai': {
                'endpoint_configured': False,
                'api_key_configured': True,
                'deployment': 'gpt-4o'
            },
            'embedding': {
                'base_url_configured': True,
                'api_key_configured': True,
                'provider': 'azure'
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'password_configured': True
            },
            'workflow': {
                'nodes_configured': True,
                'edges_configured': True,
                'agents_configured': True
            }
        }
        
        health = get_health_status()
        
        # Overall status is DEGRADED because Azure OpenAI is not fully configured
        assert health['status'] == 'DEGRADED'
        assert health['subsystems']['azure_openai']['status'] == 'DEGRADED'
    
    @patch('server.a2a_server.get_config')
    @patch('server.a2a_server.validate_configuration')
    def test_get_health_status_degraded_missing_workflow(self, mock_validate, mock_get_config):
        """Test health status returns DEGRADED when Workflow is missing"""
        mock_config = Mock()
        mock_config.version = "1.0.0"
        mock_config.environment = "test"
        mock_get_config.return_value = mock_config
        
        mock_validate.return_value = {
            'azure_openai': {
                'endpoint_configured': True,
                'api_key_configured': True,
                'deployment': 'gpt-4o'
            },
            'embedding': {
                'base_url_configured': True,
                'api_key_configured': True,
                'provider': 'azure'
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'password_configured': True
            },
            'workflow': {
                'nodes_configured': False,
                'edges_configured': True,
                'agents_configured': True
            }
        }
        
        health = get_health_status()
        
        # Overall status is DEGRADED because Workflow is not fully configured
        assert health['status'] == 'DEGRADED'
        assert health['subsystems']['workflow_config']['status'] == 'DEGRADED'
    
    @patch('server.a2a_server.get_config')
    @patch('server.a2a_server.validate_configuration')
    def test_get_health_status_all_systems_up(self, mock_validate, mock_get_config):
        """Test health status when all systems are configured"""
        mock_config = Mock()
        mock_config.version = "1.0.0"
        mock_config.environment = "production"
        mock_get_config.return_value = mock_config
        
        mock_validate.return_value = {
            'azure_openai': {
                'endpoint_configured': True,
                'api_key_configured': True,
                'deployment': 'gpt-4o'
            },
            'embedding': {
                'base_url_configured': True,
                'api_key_configured': True,
                'provider': 'azure'
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'password_configured': True
            },
            'workflow': {
                'nodes_configured': True,
                'edges_configured': True,
                'agents_configured': True
            }
        }
        
        health = get_health_status()
        
        assert health['status'] == 'UP'
        assert health['subsystems']['azure_openai']['status'] == 'UP'
        assert health['subsystems']['embedding_service']['status'] == 'UP'
        assert health['subsystems']['database']['status'] == 'UP'
        assert health['subsystems']['workflow_config']['status'] == 'UP'
    
    @pytest.mark.asyncio
    @patch('server.a2a_server.get_health_status')
    async def test_health_handler(self, mock_get_health):
        """Test health handler returns JSON response"""
        mock_health = {
            'status': 'UP',
            'timestamp': '2025-11-23T16:00:00Z',
            'version': '1.0.0',
            'environment': 'test',
            'subsystems': {}
        }
        mock_get_health.return_value = mock_health
        
        mock_request = Mock()
        response = await health_handler(mock_request)
        
        # Response is a Starlette JSONResponse
        assert response.status_code == 200
        assert response.media_type == 'application/json'
    
    def test_health_status_includes_timestamp(self):
        """Test health status includes ISO 8601 timestamp"""
        with patch('server.a2a_server.get_config') as mock_config, \
             patch('server.a2a_server.validate_configuration') as mock_validate:
            
            mock_config.return_value = Mock(version="1.0.0", environment="test")
            mock_validate.return_value = {
                'azure_openai': {'endpoint_configured': False, 'api_key_configured': False, 'deployment': 'gpt-4o'},
                'embedding': {'base_url_configured': False, 'api_key_configured': False, 'provider': 'azure'},
                'database': {'host': 'localhost', 'port': 5432, 'password_configured': False},
                'workflow': {'nodes_configured': False, 'edges_configured': False, 'agents_configured': False}
            }
            
            health = get_health_status()
            
            assert 'timestamp' in health
            # Should be ISO 8601 format with Z suffix
            assert health['timestamp'].endswith('Z')
            # Should be parseable as datetime
            datetime.fromisoformat(health['timestamp'].replace('Z', '+00:00'))
    
    def test_health_status_subsystem_details(self):
        """Test health status includes detailed subsystem information"""
        with patch('server.a2a_server.get_config') as mock_config, \
             patch('server.a2a_server.validate_configuration') as mock_validate:
            
            mock_config.return_value = Mock(version="1.0.0", environment="test")
            mock_validate.return_value = {
                'azure_openai': {
                    'endpoint_configured': True,
                    'api_key_configured': True,
                    'deployment': 'gpt-4o'
                },
                'embedding': {
                    'base_url_configured': False,
                    'api_key_configured': False,
                    'provider': 'azure'
                },
                'database': {
                    'host': 'db.example.com',
                    'port': 5433,
                    'password_configured': True
                },
                'workflow': {
                    'nodes_configured': True,
                    'edges_configured': False,
                    'agents_configured': True
                }
            }
            
            health = get_health_status()
            
            # Check Azure OpenAI details
            azure = health['subsystems']['azure_openai']
            assert azure['endpoint_configured'] == True
            assert azure['api_key_configured'] == True
            assert azure['deployment'] == 'gpt-4o'
            
            # Check Embedding details
            embed = health['subsystems']['embedding_service']
            assert embed['provider'] == 'azure'
            assert embed['base_url_configured'] == False
            
            # Check Database details
            db = health['subsystems']['database']
            assert db['host'] == 'db.example.com'
            assert db['port'] == 5433
            assert db['password_configured'] == True
            
            # Check Workflow details
            workflow = health['subsystems']['workflow_config']
            assert workflow['nodes_configured'] == True
            assert workflow['edges_configured'] == False
            assert workflow['agents_configured'] == True


class TestDegradedStart:
    """Tests for degraded start functionality"""
    
    @patch('server.agent_factory.config')
    @patch('server.agent_factory.AzureOpenAIChatClient')
    def test_agent_factory_creates_without_azure_config(self, mock_client_class, mock_config):
        """Test AgentFactory can be created without Azure OpenAI configuration"""
        from server.agent_factory import AgentFactory
        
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
        
        # Should not raise an exception
        assert factory is not None
        # Azure client should be None when config is missing
        assert factory.azure_client is None
    
    @pytest.mark.asyncio
    async def test_local_agent_fails_without_azure_client(self):
        """Test creating local agent fails gracefully without Azure client"""
        from server.agent_factory import AgentFactory
        from server.orchestrator_models import AgentConfig, AgentType
        
        # Use False to explicitly disable Azure client
        factory = AgentFactory(azure_client=False)
        
        config = AgentConfig(
            id="local-agent",
            name="Local Agent",
            type=AgentType.LOCAL_AGENT,
            instructions="You are helpful"
        )
        
        with pytest.raises(RuntimeError, match="Azure OpenAI client not configured"):
            await factory._create_local_agent(config)
    
    @patch('server.a2a_server.CardFactory')
    @patch('server.a2a_server.OrchestratorAgentExecutor')
    @patch('server.a2a_server.InMemoryTaskStore')
    @patch('server.a2a_server.DefaultRequestHandler')
    @patch('server.a2a_server.A2AStarletteApplication')
    def test_server_starts_without_config(
        self,
        mock_starlette_app,
        mock_handler,
        mock_task_store,
        mock_executor,
        mock_card_factory
    ):
        """Test server can start without environment configuration"""
        mock_card = Mock()
        mock_card_factory.return_value.create_default_agent_card.return_value = mock_card
        
        mock_app = Mock()
        mock_app.routes = []
        mock_starlette_app.return_value.build.return_value = mock_app
        
        # Should not raise an exception
        app = create_a2a_fastapi_app()
        
        assert app is not None
        # Should have added multiple routes including /invoke, /tasks, /health, /status, /api, homepage
        assert len(mock_app.routes) >= 6  # At least 6 routes (invoke, tasks, openapi, swagger, health, status, homepage)
    
    @patch('server.a2a_server.CardFactory')
    @patch('server.a2a_server.OrchestratorAgentExecutor')
    @patch('server.a2a_server.InMemoryTaskStore')
    @patch('server.a2a_server.DefaultRequestHandler')
    @patch('server.a2a_server.A2AStarletteApplication')
    def test_health_endpoint_registered(
        self,
        mock_starlette_app,
        mock_handler,
        mock_task_store,
        mock_executor,
        mock_card_factory
    ):
        """Test health endpoint is registered during app creation"""
        mock_card = Mock()
        mock_card_factory.return_value.create_default_agent_card.return_value = mock_card
        
        mock_app = Mock()
        mock_routes_list = Mock()
        mock_app.routes = mock_routes_list
        mock_starlette_app.return_value.build.return_value = mock_app
        
        app = create_a2a_fastapi_app()
        
        # Should have called insert twice (for status and health routes)
        assert mock_routes_list.insert.call_count == 2
