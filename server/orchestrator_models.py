# orchestrator_models.py
"""
Pydantic models for workflow definition and orchestrator configuration.
"""

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict
from enum import Enum


class AgentType(str, Enum):
    """Supported agent types"""
    A2A_AGENT = "a2a_agent"
    A2A_HTTP_AGENT = "a2a_http_agent"
    LOCAL_AGENT = "local_agent"
    AZURE_AGENT = "azure_agent"


class ExecutionPattern(str, Enum):
    """Supported workflow execution patterns"""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    CUSTOM = "custom"


class AgentConfig(BaseModel):
    """Configuration for an individual agent"""
    id: str = Field(..., description="Unique identifier for the agent")
    name: str = Field(..., description="Human-readable name for the agent")
    type: AgentType = Field(..., description="Type of agent (a2a_agent, local_agent, etc.)")
    url: Optional[str] = Field(None, description="URL for A2A agents")
    instructions: Optional[str] = Field(None, description="Instructions for local agents")
    description: Optional[str] = Field(None, description="Agent description")
    timeout: Optional[int] = Field(30, description="Timeout in seconds")
    retry_count: Optional[int] = Field(3, description="Number of retries on failure")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")

    @field_validator('url')
    @classmethod
    def validate_url_for_a2a_agent(cls, v, info):
        """Ensure A2A agents have URLs"""
        if info.data:
            agent_type = info.data.get('type')
            if agent_type in [AgentType.A2A_AGENT, AgentType.A2A_HTTP_AGENT] and not v:
                raise ValueError('A2A agents must have a URL')
        return v

    @field_validator('instructions')
    @classmethod
    def validate_instructions_for_local_agent(cls, v, info):
        """Ensure local agents have instructions"""
        if info.data and info.data.get('type') == AgentType.LOCAL_AGENT and not v:
            raise ValueError('Local agents must have instructions')
        return v


class TaskConfig(BaseModel):
    """Configuration for a workflow task"""
    id: str = Field(..., description="Unique task identifier")
    agent_id: str = Field(..., description="ID of agent to execute this task")
    description: str = Field(..., description="Task description")
    depends_on: List[str] = Field(default_factory=list, description="List of task IDs this task depends on")
    input_mapping: Optional[Dict[str, str]] = Field(default_factory=dict, description="How to map inputs")
    output_mapping: Optional[Dict[str, str]] = Field(default_factory=dict, description="How to map outputs")
    condition: Optional[str] = Field(None, description="Condition for task execution")


class EdgeConfig(BaseModel):
    """Configuration for workflow edges (connections between agents)"""
    from_agent: str = Field(..., description="Source agent ID")
    to_agent: str = Field(..., description="Target agent ID")
    condition: Optional[str] = Field(None, description="CEL condition expression for edge traversal")
    transform: Optional[str] = Field(None, description="Message transformation")
    weight: Optional[float] = Field(1.0, description="Edge weight for routing")
    priority: Optional[int] = Field(None, description="Edge priority for routing decisions")
    
    # Internal fields for parsed CEL expression (not serialized)
    _parsed_condition: Optional[Any] = None
    
    model_config = ConfigDict(
        arbitrary_types_allowed=True
    )
    
    def evaluate_condition(self, context: Dict[str, Any]) -> bool:
        """
        Evaluate the CEL condition with the given context.
        
        Args:
            context: Dictionary containing variables for evaluation (e.g., message, output)
            
        Returns:
            bool: True if condition evaluates to true, False otherwise
        """
        if not self.condition:
            return True  # No condition means always traverse
        
        if self._parsed_condition is None:
            return True  # If not parsed yet, default to True
        
        try:
            from .cel_utils import get_cel_evaluator
            evaluator = get_cel_evaluator()
            return evaluator.evaluate(self._parsed_condition, context)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.exception(f"Failed to evaluate condition '{self.condition}': {e}")
            return False  # Default to False on evaluation error


class NodeConfig(BaseModel):
    """Configuration for workflow nodes (agents with execution flags)"""
    name: str = Field(..., description="Node name/identifier")
    type: str = Field(..., description="Node type (e.g., 'Agent', 'Decision', etc.)")
    agent_ref: Optional[str] = Field(None, description="Reference to agent name", alias="agentRef")
    start: Optional[bool] = Field(False, description="Whether this is a start node")
    terminal: Optional[bool] = Field(False, description="Whether this is a terminal node")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional node metadata")
    
    model_config = ConfigDict(
        populate_by_name=True
    )


class CheckpointConfig(BaseModel):
    """Configuration for workflow checkpoints"""
    enabled: bool = Field(True, description="Enable checkpointing")
    save_interval: Optional[int] = Field(10, description="Save interval in seconds")
    max_checkpoints: Optional[int] = Field(5, description="Maximum checkpoints to keep")
    storage_path: Optional[str] = Field("./checkpoints", description="Checkpoint storage path")


class EventConfig(BaseModel):
    """Configuration for workflow events"""
    enable_logging: bool = Field(True, description="Enable event logging")
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"] = "INFO"
    event_handlers: Optional[List[str]] = Field(default_factory=list, description="Custom event handlers")


class ExecutorConfig(BaseModel):
    """Configuration for workflow executor"""
    max_concurrent: Optional[int] = Field(5, description="Maximum concurrent executions")
    timeout: Optional[int] = Field(300, description="Executor timeout")
    memory_limit: Optional[str] = Field("1GB", description="Memory limit for executor")


class ExecutionConfig(BaseModel):
    """Workflow execution configuration"""
    pattern: ExecutionPattern = ExecutionPattern.SEQUENTIAL
    timeout: Optional[int] = 300
    retry_policy: Optional[Dict[str, Any]] = None
    error_handling: Literal["fail_fast", "continue", "retry"] = "fail_fast"
    parallel_limit: Optional[int] = None
    
    # Enhanced Agent Framework concepts
    edges: List[EdgeConfig] = Field(default_factory=list, description="Workflow edges between agents")
    nodes: Optional[List[NodeConfig]] = Field(default_factory=list, description="Workflow nodes with execution metadata")
    checkpoints: CheckpointConfig = Field(
        default_factory=lambda: CheckpointConfig(
            enabled=True,
            save_interval=10,
            max_checkpoints=5,
            storage_path="./checkpoints"
        ), 
        description="Checkpoint configuration"
    )
    events: EventConfig = Field(
        default_factory=lambda: EventConfig(enable_logging=True), 
        description="Event configuration"
    )
    executor: ExecutorConfig = Field(
        default_factory=lambda: ExecutorConfig(
            max_concurrent=5,
            timeout=300,
            memory_limit="1GB"
        ), 
        description="Executor configuration"
    )


class WorkflowDefinition(BaseModel):
    """Complete workflow definition - supports node-based workflows from environment"""
    name: str = Field(..., description="Workflow name")
    version: str = Field("1.0", description="Workflow version")
    description: Optional[str] = Field(None, description="Workflow description")
    
    agents: List[AgentConfig] = Field(..., description="List of agents in the workflow")
    execution: ExecutionConfig = ExecutionConfig()
    
    # Optional fields for backward compatibility or extended functionality
    tasks: Optional[List[TaskConfig]] = Field(default_factory=list, description="List of tasks (legacy, not used in node-based workflows)")
    variables: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Workflow variables")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")


class OrchestrationRequest(BaseModel):
    """Request to execute a workflow - orchestrator loads from environment by default"""
    workflow_definition: Optional[WorkflowDefinition] = Field(None, description="Inline workflow definition (optional)")
    # Runtime parameters
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional runtime context")
    execution_options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Override execution options")


class OrchestrationResponse(BaseModel):
    """Response from workflow execution"""
    workflow_id: str = Field(..., description="Unique workflow execution ID")
    status: Literal["success", "failed", "partial"] = Field(..., description="Execution status")
    result: str = Field(..., description="Final workflow result")
    execution_time: float = Field(..., description="Execution time in seconds")
    
    agent_results: List[Dict[str, Any]] = Field(default_factory=list, description="Results from each agent")
    errors: List[str] = Field(default_factory=list, description="Any errors encountered")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")


class AgentExecutionResult(BaseModel):
    """Result from a single agent execution"""
    agent_id: str
    agent_name: str
    task_id: str
    status: Literal["success", "failed", "skipped"]
    result: Optional[str] = None
    error: Optional[str] = None
    execution_time: float
    metadata: Dict[str, Any] = Field(default_factory=dict)