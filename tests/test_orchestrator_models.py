"""
Unit tests for orchestrator models
"""

import pytest
from pydantic import ValidationError
from server.orchestrator_models import (
    AgentConfig,
    AgentType,
    TaskConfig,
    EdgeConfig,
    NodeConfig,
    WorkflowDefinition,
    ExecutionConfig,
    ExecutionPattern,
    OrchestrationRequest,
    OrchestrationResponse,
    AgentExecutionResult
)


class TestAgentConfig:
    """Tests for AgentConfig model"""
    
    def test_valid_local_agent(self):
        """Test creating a valid local agent configuration"""
        agent = AgentConfig(
            id="agent1",
            name="Test Agent",
            type=AgentType.LOCAL_AGENT,
            instructions="You are a helpful assistant"
        )
        
        assert agent.id == "agent1"
        assert agent.type == AgentType.LOCAL_AGENT
        assert agent.instructions == "You are a helpful assistant"
    
    def test_valid_a2a_agent(self):
        """Test creating a valid A2A agent configuration"""
        agent = AgentConfig(
            id="agent2",
            name="A2A Agent",
            type=AgentType.A2A_AGENT,
            url="http://localhost:8080"
        )
        
        assert agent.id == "agent2"
        assert agent.type == AgentType.A2A_AGENT
        assert agent.url == "http://localhost:8080"
    
    def test_a2a_agent_allows_optional_url(self):
        """Test that A2A agent can be created without URL initially"""
        agent = AgentConfig(
            id="agent3",
            name="A2A Agent Without URL",
            type=AgentType.A2A_AGENT
        )
        assert agent.url is None
    
    def test_local_agent_allows_optional_instructions(self):
        """Test that local agent can be created without instructions initially"""
        agent = AgentConfig(
            id="agent4",
            name="Local Agent Without Instructions",
            type=AgentType.LOCAL_AGENT
        )
        assert agent.instructions is None


class TestEdgeConfig:
    """Tests for EdgeConfig model"""
    
    def test_edge_without_condition(self):
        """Test creating edge without condition"""
        edge = EdgeConfig(
            from_agent="agent1",
            to_agent="agent2"
        )
        
        assert edge.from_agent == "agent1"
        assert edge.to_agent == "agent2"
        assert edge.condition is None
        assert edge.weight == 1.0
    
    def test_edge_with_condition(self):
        """Test creating edge with CEL condition"""
        edge = EdgeConfig(
            from_agent="agent1",
            to_agent="agent2",
            condition="message.output.validated == true"
        )
        
        assert edge.condition == "message.output.validated == true"
    
    def test_evaluate_condition_without_condition(self):
        """Test condition evaluation without condition returns True"""
        edge = EdgeConfig(
            from_agent="agent1",
            to_agent="agent2"
        )
        
        result = edge.evaluate_condition({})
        assert result is True


class TestNodeConfig:
    """Tests for NodeConfig model"""
    
    def test_start_node(self):
        """Test creating a start node"""
        node = NodeConfig(
            name="start-node",
            type="Agent",
            agent_ref="agent1",
            start=True
        )
        
        assert node.name == "start-node"
        assert node.start is True
        assert node.terminal is False
    
    def test_terminal_node(self):
        """Test creating a terminal node"""
        node = NodeConfig(
            name="end-node",
            type="Agent",
            agent_ref="agent2",
            terminal=True
        )
        
        assert node.name == "end-node"
        assert node.terminal is True
        assert node.start is False


class TestWorkflowDefinition:
    """Tests for WorkflowDefinition model"""
    
    def test_minimal_workflow(self):
        """Test creating minimal workflow definition"""
        agent = AgentConfig(
            id="agent1",
            name="Agent 1",
            type=AgentType.LOCAL_AGENT,
            instructions="Test instructions"
        )
        
        workflow = WorkflowDefinition(
            name="test-workflow",
            agents=[agent]
        )
        
        assert workflow.name == "test-workflow"
        assert len(workflow.agents) == 1
        assert workflow.version == "1.0"
    
    def test_workflow_with_execution_config(self):
        """Test workflow with execution configuration"""
        agent = AgentConfig(
            id="agent1",
            name="Agent 1",
            type=AgentType.LOCAL_AGENT,
            instructions="Test instructions"
        )
        
        execution = ExecutionConfig(
            pattern=ExecutionPattern.SEQUENTIAL,
            timeout=60
        )
        
        workflow = WorkflowDefinition(
            name="test-workflow",
            agents=[agent],
            execution=execution
        )
        
        assert workflow.execution.pattern == ExecutionPattern.SEQUENTIAL
        assert workflow.execution.timeout == 60


class TestOrchestrationResponse:
    """Tests for OrchestrationResponse model"""
    
    def test_successful_response(self):
        """Test creating successful orchestration response"""
        response = OrchestrationResponse(
            workflow_id="wf-123",
            status="success",
            result="Workflow completed successfully",
            execution_time=1.5,
            agent_results=[],
            errors=[],
            metadata={}
        )
        
        assert response.workflow_id == "wf-123"
        assert response.status == "success"
        assert response.execution_time == 1.5
    
    def test_failed_response(self):
        """Test creating failed orchestration response"""
        response = OrchestrationResponse(
            workflow_id="wf-456",
            status="failed",
            result="",
            execution_time=0.5,
            agent_results=[],
            errors=["Agent execution failed"],
            metadata={}
        )
        
        assert response.status == "failed"
        assert len(response.errors) == 1


class TestAgentExecutionResult:
    """Tests for AgentExecutionResult model"""
    
    def test_successful_execution_result(self):
        """Test creating successful execution result"""
        result = AgentExecutionResult(
            agent_id="agent1",
            agent_name="Test Agent",
            task_id="task1",
            status="success",
            result="Task completed",
            execution_time=0.5,
            metadata={}
        )
        
        assert result.status == "success"
        assert result.result == "Task completed"
        assert result.error is None
    
    def test_failed_execution_result(self):
        """Test creating failed execution result"""
        result = AgentExecutionResult(
            agent_id="agent2",
            agent_name="Failed Agent",
            task_id="task2",
            status="failed",
            error="Connection timeout",
            execution_time=0.1,
            metadata={}
        )
        
        assert result.status == "failed"
        assert result.error == "Connection timeout"
        assert result.result is None
