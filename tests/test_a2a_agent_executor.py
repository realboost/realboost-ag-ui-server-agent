"""
Unit tests for A2A agent executor
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from server.a2a_agent_executor import OrchestratorAgentExecutor


class TestOrchestratorAgentExecutor:
    """Tests for OrchestratorAgentExecutor class"""
    
    @patch('server.a2a_agent_executor.DynamicOrchestrator')
    def test_initialization(self, mock_orchestrator):
        """Test agent executor initialization"""
        mock_orchestrator.return_value = Mock()
        executor = OrchestratorAgentExecutor()
        
        assert executor.orchestrator is not None
    
    @pytest.mark.asyncio
    @patch('server.a2a_agent_executor.DynamicOrchestrator')
    async def test_execute_with_message(self, mock_orchestrator_class):
        """Test execution with valid message context"""
        mock_orchestrator = Mock()
        mock_orchestrator.execute_workflow_with_input = AsyncMock(
            return_value=Mock(result="Test result")
        )
        mock_orchestrator_class.return_value = mock_orchestrator
        
        executor = OrchestratorAgentExecutor()
        
        mock_context = Mock()
        mock_context.message = Mock()
        mock_context.context_id = "ctx-123"
        mock_context.task_id = "task-123"
        
        mock_queue = AsyncMock()
        
        with patch('server.a2a_agent_executor.get_message_text', return_value="Test input"):
            await executor.execute(mock_context, mock_queue)
        
        mock_queue.enqueue_event.assert_called()
    
    @pytest.mark.asyncio
    @patch('server.a2a_agent_executor.DynamicOrchestrator')
    async def test_execute_with_error(self, mock_orchestrator_class):
        """Test execution error handling"""
        mock_orchestrator = Mock()
        mock_orchestrator.execute_workflow_with_input = AsyncMock(
            side_effect=Exception("Test error")
        )
        mock_orchestrator_class.return_value = mock_orchestrator
        
        executor = OrchestratorAgentExecutor()
        
        mock_context = Mock()
        mock_context.message = None
        mock_context.context_id = "ctx-123"
        mock_context.task_id = "task-123"
        
        mock_queue = AsyncMock()
        
        await executor.execute(mock_context, mock_queue)
        
        mock_queue.enqueue_event.assert_called()
    
    @pytest.mark.asyncio
    @patch('server.a2a_agent_executor.DynamicOrchestrator')
    async def test_cancel(self, mock_orchestrator_class):
        """Test cancel method"""
        mock_orchestrator_class.return_value = Mock()
        executor = OrchestratorAgentExecutor()
        
        mock_context = Mock()
        mock_queue = AsyncMock()
        
        await executor.cancel(mock_context, mock_queue)
        
        mock_queue.enqueue_event.assert_called_once()
