"""
Pytest configuration and shared fixtures for tests
"""

import pytest
import os
from pathlib import Path
from typing import Dict, Any
from unittest.mock import Mock, AsyncMock, MagicMock
from agent_framework.azure import AzureOpenAIChatClient
from server.config import ArtConfig


@pytest.fixture
def mock_azure_client():
    """Mock Azure OpenAI client"""
    client = Mock(spec=AzureOpenAIChatClient)
    client.create_agent = AsyncMock()
    return client


@pytest.fixture
def test_config():
    """Test configuration with mock values"""
    return ArtConfig(
        name="Test Orchestrator",
        version="1.0.0",
        environment="test",
        debug=True,
        llm_endpoint="https://test.openai.azure.com",
        llm_key="test-key",
        llm_deployment_name="gpt-4",
        workflow_nodes='[{"name":"test-node","type":"Agent","agentRef":"test-agent","start":true}]',
        workflow_edges='[{"from":"test-node","to":"test-node"}]',
        workflow_agent_list='[{"agentName":"test-agent","agentUrl":"http://localhost:8080"}]'
    )


@pytest.fixture
def sample_agent_config():
    """Sample agent configuration"""
    from server.orchestrator_models import AgentConfig, AgentType
    
    return AgentConfig(
        id="test-agent",
        name="Test Agent",
        type=AgentType.A2A_AGENT,
        url="http://localhost:8080",
        description="Test agent for unit tests",
        timeout=30,
        retry_count=3
    )


@pytest.fixture
def sample_workflow_definition():
    """Sample workflow definition"""
    from server.orchestrator_models import (
        WorkflowDefinition,
        AgentConfig,
        AgentType,
        ExecutionConfig,
        ExecutionPattern
    )
    
    agent = AgentConfig(
        id="agent1",
        name="Agent 1",
        type=AgentType.LOCAL_AGENT,
        instructions="You are a helpful assistant"
    )
    
    return WorkflowDefinition(
        name="test-workflow",
        version="1.0",
        description="Test workflow",
        agents=[agent],
        execution=ExecutionConfig(pattern=ExecutionPattern.SEQUENTIAL)
    )


@pytest.fixture
def mock_chat_message():
    """Mock ChatMessage for testing"""
    from agent_framework import ChatMessage, Role
    
    return ChatMessage(
        role=Role.ASSISTANT,
        text="Test response"
    )


@pytest.fixture
def temp_checkpoint_dir(tmp_path):
    """Temporary directory for checkpoints"""
    checkpoint_dir = tmp_path / "checkpoints"
    checkpoint_dir.mkdir()
    return str(checkpoint_dir)


@pytest.fixture(autouse=True)
def reset_env_vars():
    """Reset environment variables before each test"""
    original_env = os.environ.copy()
    yield
    os.environ.clear()
    os.environ.update(original_env)
