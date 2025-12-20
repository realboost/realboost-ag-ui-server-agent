"""
Unit tests for workflow designer
"""

import pytest
import json
from unittest.mock import Mock, patch
from server.workflow_designer import WorkflowDesigner
from server.orchestrator_models import (
    WorkflowDefinition,
    NodeConfig,
    EdgeConfig,
    AgentConfig
)


class TestWorkflowDesigner:
    """Tests for WorkflowDesigner class"""
    
    def test_parse_nodes_from_config(self):
        """Test parsing nodes from configuration"""
        mock_config = Mock()
        mock_config.workflow_nodes = json.dumps([
            {
                "name": "node1",
                "type": "Agent",
                "agentRef": "agent1",
                "start": True
            },
            {
                "name": "node2",
                "type": "Agent",
                "agentRef": "agent2",
                "terminal": True
            }
        ])
        
        nodes = WorkflowDesigner._parse_nodes_from_config(mock_config)
        
        assert len(nodes) == 2
        assert nodes[0].name == "node1"
        assert nodes[0].start is True
        assert nodes[1].terminal is True
    
    def test_parse_nodes_empty_config(self):
        """Test parsing nodes with empty config raises error"""
        mock_config = Mock()
        mock_config.workflow_nodes = "[]"
        
        with pytest.raises(ValueError, match="WORKFLOW_NODES is required"):
            WorkflowDesigner._parse_nodes_from_config(mock_config)
    
    def test_parse_nodes_invalid_json(self):
        """Test parsing nodes with invalid JSON raises error"""
        mock_config = Mock()
        mock_config.workflow_nodes = "invalid json"
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            WorkflowDesigner._parse_nodes_from_config(mock_config)
    
    def test_parse_edges_from_config(self):
        """Test parsing edges from configuration"""
        mock_config = Mock()
        mock_config.workflow_edges = json.dumps([
            {
                "from": "node1",
                "to": "node2",
                "when": "message.output.validated == true"
            }
        ])
        
        edges = WorkflowDesigner._parse_edges_from_config(mock_config)
        
        assert len(edges) == 1
        assert edges[0].from_agent == "node1"
        assert edges[0].to_agent == "node2"
        assert edges[0].condition == "message.output.validated == true"
    
    def test_parse_edges_empty_config(self):
        """Test parsing edges with empty config raises error"""
        mock_config = Mock()
        mock_config.workflow_edges = "[]"
        
        with pytest.raises(ValueError, match="WORKFLOW_EDGES is required"):
            WorkflowDesigner._parse_edges_from_config(mock_config)
    
    def test_parse_agents_from_config(self):
        """Test parsing agents from configuration"""
        mock_config = Mock()
        mock_config.workflow_agent_list = json.dumps([
            {
                "agentName": "test-agent",
                "agentUrl": "http://localhost:8080"
            }
        ])
        
        nodes = [
            NodeConfig(
                name="node1",
                type="Agent",
                agent_ref="test-agent"
            )
        ]
        
        agents = WorkflowDesigner._parse_agents_from_config(nodes, mock_config)
        
        assert len(agents) == 1
        assert agents[0].id == "test-agent"
        assert agents[0].url == "http://localhost:8080"
    
    def test_parse_agents_with_response_schema(self):
        """Test parsing agents with response schema"""
        mock_config = Mock()
        mock_config.workflow_agent_list = json.dumps([
            {
                "agentName": "schema-agent",
                "agentUrl": "http://localhost:8080",
                "response": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "result": {"type": "string"}
                        }
                    }
                }
            }
        ])
        
        nodes = [
            NodeConfig(
                name="node1",
                type="Agent",
                agent_ref="schema-agent"
            )
        ]
        
        agents = WorkflowDesigner._parse_agents_from_config(nodes, mock_config)
        
        assert len(agents) == 1
        assert "response_schema" in agents[0].metadata
    
    @patch('server.workflow_designer.get_config')
    def test_load_from_env(self, mock_get_config):
        """Test loading complete workflow from environment"""
        mock_config = Mock()
        mock_config.workflow_nodes = json.dumps([
            {
                "name": "start-node",
                "type": "Agent",
                "agentRef": "agent1",
                "start": True
            }
        ])
        mock_config.workflow_edges = json.dumps([
            {
                "from": "start-node",
                "to": "start-node"
            }
        ])
        mock_config.workflow_agent_list = json.dumps([
            {
                "agentName": "agent1",
                "agentUrl": "http://localhost:8080"
            }
        ])
        mock_get_config.return_value = mock_config
        
        with patch('server.workflow_designer.WorkflowDesigner._parse_cel_conditions'):
            workflow = WorkflowDesigner.load_from_env()
        
        assert isinstance(workflow, WorkflowDefinition)
        assert len(workflow.agents) == 1
        assert len(workflow.execution.nodes) == 1
        assert len(workflow.execution.edges) == 1
    
    def test_validate_workflow_structure(self):
        """Test workflow structure validation"""
        from server.orchestrator_models import AgentType, ExecutionConfig
        
        workflow = WorkflowDefinition(
            name="test-workflow",
            agents=[
                AgentConfig(
                    id="agent1",
                    name="Agent 1",
                    type=AgentType.A2A_AGENT,
                    url="http://localhost:8080"
                )
            ],
            execution=ExecutionConfig(
                nodes=[
                    NodeConfig(
                        name="node1",
                        type="Agent",
                        agent_ref="agent1"
                    )
                ],
                edges=[
                    EdgeConfig(
                        from_agent="node1",
                        to_agent="node1"
                    )
                ]
            )
        )
        
        result = WorkflowDesigner.validate_workflow_structure(workflow)
        assert result is True
