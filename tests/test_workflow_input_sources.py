"""
Unit tests for workflow input sources
"""

import pytest
from server.workflow_input_sources import (
    WorkflowInputSource,
    ContextInputSource,
    DefaultInputSource,
    WorkflowInputFacade
)
from server.orchestrator_models import (
    WorkflowDefinition,
    AgentConfig,
    AgentType,
    ExecutionConfig
)


class TestContextInputSource:
    """Tests for ContextInputSource class"""
    
    def test_extract_from_input_data_key(self):
        """Test extracting input from input_data key"""
        source = ContextInputSource()
        workflow = WorkflowDefinition(
            name="test",
            agents=[],
            execution=ExecutionConfig()
        )
        
        context = {"input_data": "Test input"}
        result = source.extract_input_data(workflow, context)
        
        assert result == "Test input"
    
    def test_extract_from_user_input_key(self):
        """Test extracting input from user_input key"""
        source = ContextInputSource()
        workflow = WorkflowDefinition(
            name="test",
            agents=[],
            execution=ExecutionConfig()
        )
        
        context = {"user_input": "User query"}
        result = source.extract_input_data(workflow, context)
        
        assert result == "User query"
    
    def test_extract_from_message_key(self):
        """Test extracting input from message key"""
        source = ContextInputSource()
        workflow = WorkflowDefinition(
            name="test",
            agents=[],
            execution=ExecutionConfig()
        )
        
        context = {"message": "Message content"}
        result = source.extract_input_data(workflow, context)
        
        assert result == "Message content"
    
    def test_empty_context(self):
        """Test extracting from empty context"""
        source = ContextInputSource()
        workflow = WorkflowDefinition(
            name="test",
            agents=[],
            execution=ExecutionConfig()
        )
        
        result = source.extract_input_data(workflow, {})
        assert result == ""
    
    def test_get_source_type(self):
        """Test source type identifier"""
        source = ContextInputSource()
        assert source.get_source_type() == "context"


class TestDefaultInputSource:
    """Tests for DefaultInputSource class"""
    
    def test_extract_input_data(self):
        """Test extracting default input"""
        source = DefaultInputSource()
        workflow = WorkflowDefinition(
            name="test-workflow",
            description="Test description",
            agents=[],
            execution=ExecutionConfig()
        )
        
        result = source.extract_input_data(workflow, {})
        
        assert "test-workflow" in result
        assert "Test description" in result
    
    def test_get_source_type(self):
        """Test source type identifier"""
        source = DefaultInputSource()
        assert source.get_source_type() == "default"


class TestWorkflowInputFacade:
    """Tests for WorkflowInputFacade class"""
    
    def test_initialization(self):
        """Test facade initialization"""
        facade = WorkflowInputFacade()
        
        assert len(facade.input_sources) > 0
        assert any(isinstance(s, ContextInputSource) for s in facade.input_sources)
    
    def test_extract_from_context_source(self):
        """Test extracting input using facade"""
        facade = WorkflowInputFacade()
        workflow = WorkflowDefinition(
            name="test",
            agents=[],
            execution=ExecutionConfig()
        )
        
        context = {"input_data": "Test input"}
        result = facade.extract_input_data(workflow, context)
        
        assert result["input_data"] == "Test input"
        assert result["source_type"] == "context"
    
    def test_fallback_to_default(self):
        """Test falling back to default source"""
        facade = WorkflowInputFacade()
        workflow = WorkflowDefinition(
            name="test-workflow",
            agents=[],
            execution=ExecutionConfig()
        )
        
        result = facade.extract_input_data(workflow, {})
        
        assert "input_data" in result
        assert "test-workflow" in result["input_data"]
    
    def test_add_input_source(self):
        """Test adding custom input source"""
        facade = WorkflowInputFacade()
        initial_count = len(facade.input_sources)
        
        custom_source = DefaultInputSource()
        facade.add_input_source(custom_source)
        
        assert len(facade.input_sources) == initial_count + 1
    
    def test_add_input_source_with_priority(self):
        """Test adding input source with priority"""
        facade = WorkflowInputFacade()
        
        custom_source = DefaultInputSource()
        facade.add_input_source(custom_source, priority=0)
        
        assert facade.input_sources[0] == custom_source
    
    def test_remove_input_source(self):
        """Test removing input source by type"""
        facade = WorkflowInputFacade()
        
        facade.remove_input_source("default")
        
        assert all(s.get_source_type() != "default" for s in facade.input_sources)
    
    def test_get_available_sources(self):
        """Test getting list of available source types"""
        facade = WorkflowInputFacade()
        
        sources = facade.get_available_sources()
        
        assert isinstance(sources, list)
        assert "context" in sources
        assert "default" in sources
