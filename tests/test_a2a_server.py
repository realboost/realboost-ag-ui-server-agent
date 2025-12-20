"""
Unit tests for A2A server
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from server.a2a_server import create_a2a_fastapi_app


class TestA2AServer:
    """Tests for A2A server creation"""
    
    @patch('server.a2a_server.CardFactory')
    @patch('server.a2a_server.OrchestratorAgentExecutor')
    @patch('server.a2a_server.InMemoryTaskStore')
    @patch('server.a2a_server.DefaultRequestHandler')
    @patch('server.a2a_server.A2AStarletteApplication')
    def test_create_a2a_fastapi_app(
        self,
        mock_starlette_app,
        mock_handler,
        mock_task_store,
        mock_executor,
        mock_card_factory
    ):
        """Test A2A FastAPI app creation"""
        mock_card = Mock()
        mock_card_factory.return_value.create_default_agent_card.return_value = mock_card
        
        mock_app = Mock()
        mock_starlette_app.return_value.build.return_value = mock_app
        
        app = create_a2a_fastapi_app()
        
        assert app is not None
        mock_card_factory.assert_called_once()
        mock_executor.assert_called_once()
        mock_task_store.assert_called_once()
