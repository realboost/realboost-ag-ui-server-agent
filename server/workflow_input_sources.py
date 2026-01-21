# workflow_input_sources.py
"""
Workflow input source implementations for the facade pattern.
Provides different sources for extracting workflow input data.
"""

import logging
from typing import Dict, List, Optional, Any
from .orchestrator_models import WorkflowDefinition

logger = logging.getLogger(__name__)


class WorkflowInputSource:
    """Base interface for workflow input sources"""
    
    def extract_input_data(self, workflow: WorkflowDefinition, context: Dict[str, Any]) -> str:
        """Extract input data from the source"""
        raise NotImplementedError("Subclasses must implement extract_input_data")
    
    def get_source_type(self) -> str:
        """Return the type of input source"""
        raise NotImplementedError("Subclasses must implement get_source_type")


class ContextInputSource(WorkflowInputSource):
    """Extract input from request context - handles multiple common key names"""
    
    def extract_input_data(self, workflow: WorkflowDefinition, context: Dict[str, Any]) -> str:
        if not context:
            return ""
        
        # Try common key names for input data
        for key in ["input_data", "user_input", "input", "data", "query", "message"]:
            if key in context:
                return str(context[key])
        
        # If no specific input key found, try to extract from context values
        if context:
            # Look for string values that seem like user input
            for key, value in context.items():
                if isinstance(value, str) and len(value) > 10:  # Reasonable input length
                    return value
        
        return ""
    
    def get_source_type(self) -> str:
        return "context"


class DefaultInputSource(WorkflowInputSource):
    """Default fallback input source"""
    
    def extract_input_data(self, workflow: WorkflowDefinition, context: Dict[str, Any]) -> str:
        return f"Executing workflow: {workflow.name} - {workflow.description or 'No description provided'}"
    
    def get_source_type(self) -> str:
        return "default"


class WorkflowInputFacade:
    """
    Facade for extracting workflow input data from multiple sources.
    Provides a clean interface that's independent of input format and source.
    """
    
    def __init__(self, input_sources: Optional[List[WorkflowInputSource]] = None):
        # Simplified priority-ordered input sources
        self.input_sources = input_sources or [
            ContextInputSource(),           # Highest priority: explicit context (handles multiple key names)
            DefaultInputSource()            # Fallback: workflow description
        ]
        
        logger.info(f"WorkflowInputFacade initialized with {len(self.input_sources)} input sources")
    
    def extract_input_data(self, workflow: WorkflowDefinition, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract input data using the facade pattern.
        Returns both the data and metadata about the source.
        """
        for source in self.input_sources:
            try:
                input_data = source.extract_input_data(workflow, context)
                if input_data:  # Non-empty input found
                    return {
                        "input_data": input_data,
                        "source_type": source.get_source_type(),
                        "source_class": source.__class__.__name__,
                        "metadata": {
                            "workflow_name": workflow.name,
                            "context_keys": list(context.keys()) if context else [],
                            "has_variables": bool(workflow.variables),
                            "has_tasks": bool(workflow.tasks)
                        }
                    }
            except Exception as e:
                logger.exception(f"Error extracting input from {source.get_source_type()}: {e}")
                continue
        
        # If all sources fail, return default
        default_source = DefaultInputSource()
        return {
            "input_data": default_source.extract_input_data(workflow, context),
            "source_type": "default_fallback",
            "source_class": "DefaultInputSource",
            "metadata": {
                "workflow_name": workflow.name,
                "all_sources_failed": True
            }
        }
    
    def add_input_source(self, source: WorkflowInputSource, priority: Optional[int] = None):
        """Add a new input source at specified priority (0 = highest)"""
        if priority is None:
            self.input_sources.append(source)
        else:
            self.input_sources.insert(priority, source)
        logger.info(f"Added input source: {source.get_source_type()}")
    
    def remove_input_source(self, source_type: str):
        """Remove input source by type"""
        self.input_sources = [s for s in self.input_sources if s.get_source_type() != source_type]
        logger.info(f"Removed input source: {source_type}")
    
    def get_available_sources(self) -> List[str]:
        """Get list of available input source types"""
        return [source.get_source_type() for source in self.input_sources]