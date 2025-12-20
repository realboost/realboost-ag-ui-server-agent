"""
Unit tests for response summarizer
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from agent_framework import ChatMessage, Role
from server.response_summarizer import ResponseSummarizer
from server.agent_factory import AgentFactory


class TestResponseSummarizer:
    """Tests for ResponseSummarizer class"""
    
    def test_initialization(self, mock_azure_client):
        """Test response summarizer initialization"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        assert summarizer.agent_factory == factory
        assert summarizer._summarizer_agent is None
    
    @pytest.mark.asyncio
    async def test_get_summarizer_agent_lazy_init(self, mock_azure_client):
        """Test lazy initialization of summarizer agent"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        mock_agent = Mock()
        mock_azure_client.create_agent = Mock(return_value=mock_agent)
        
        agent = await summarizer._get_summarizer_agent()
        
        assert agent == mock_agent
        assert summarizer._summarizer_agent == mock_agent
        mock_azure_client.create_agent.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_summarizer_agent_cached(self, mock_azure_client):
        """Test that summarizer agent is cached after first creation"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        mock_agent = Mock()
        mock_azure_client.create_agent.return_value = mock_agent
        
        agent1 = await summarizer._get_summarizer_agent()
        agent2 = await summarizer._get_summarizer_agent()
        
        assert agent1 is agent2
        mock_azure_client.create_agent.assert_called_once()
    
    def test_extract_text_from_messages(self, mock_azure_client):
        """Test extracting text from ChatMessage objects"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        messages = [
            ChatMessage(role=Role.ASSISTANT, text="Response 1"),
            ChatMessage(role=Role.ASSISTANT, text="Response 2")
        ]
        
        result = summarizer._extract_text_from_messages(messages)
        
        assert "Response 1" in result
        assert "Response 2" in result
    
    def test_extract_text_empty_messages(self, mock_azure_client):
        """Test extracting text from empty message list"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        result = summarizer._extract_text_from_messages([])
        
        assert result == ""
    
    @pytest.mark.asyncio
    async def test_summarize_responses_empty(self, mock_azure_client):
        """Test summarizing empty response list"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        result = await summarizer.summarize_responses([])
        
        assert result == ""
    
    @pytest.mark.asyncio
    async def test_summarize_responses_fallback(self, mock_azure_client):
        """Test fallback to text extraction on summarization error"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        messages = [
            ChatMessage(role=Role.ASSISTANT, text="Test response")
        ]
        
        mock_agent = Mock()
        mock_agent.run = AsyncMock(side_effect=Exception("Test error"))
        mock_azure_client.create_agent.return_value = mock_agent
        
        result = await summarizer.summarize_responses(messages)
        
        assert "Test response" in result
    
    def test_extract_text_only(self, mock_azure_client):
        """Test extract_text_only method"""
        factory = AgentFactory(azure_client=mock_azure_client)
        summarizer = ResponseSummarizer(factory)
        
        messages = [
            ChatMessage(role=Role.ASSISTANT, text="Test message")
        ]
        
        result = summarizer.extract_text_only(messages)
        
        assert result == "Test message"
