# card_factory.py
"""
Card Factory for creating Agent Cards
Centralizes the creation of agent cards with consistent skill definitions using A2A SDK types
"""

from typing import List, Dict, Any, Optional
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from .config import get_config


class CardFactory:
    """Factory class for creating agent cards with standardized skills using A2A SDK"""
    
    def __init__(self):
        self.base_skills = self._create_base_skills()
        self.config = get_config()
        # Use AGENT_URL from env if set, otherwise default to http://localhost:8089
        self.agent_url = getattr(self.config, 'agent_url', None) or "http://localhost:8089"
    
    def _create_base_skills(self) -> List[AgentSkill]:
        """Create the standard set of skills for the orchestrator agent using A2A SDK AgentSkill"""
        return [
            AgentSkill(
                id="workflow_execution",
                name="Workflow Execution",
                description="Execute complex multi-step workflows using Microsoft Agent Framework",
                tags=["workflow", "automation", "orchestration"],
                examples=[
                    "Execute the data processing workflow",
                    "Run the customer onboarding process",
                    "Process the quarterly report generation"
                ]
            ),
            AgentSkill(
                id="task_management",
                name="Task Management", 
                description="Manage and coordinate multiple tasks within a workflow",
                tags=["tasks", "coordination", "management"],
                examples=[
                    "Coordinate the multi-step analysis",
                    "Manage parallel processing tasks",
                    "Handle sequential workflow steps"
                ]
            ),
            AgentSkill(
                id="data_processing",
                name="Data Processing",
                description="Process and analyze various types of data inputs",
                tags=["data", "analysis", "processing"],
                examples=[
                    "Analyze the sales data",
                    "Process customer feedback",
                    "Generate insights from metrics"
                ]
            ),
            AgentSkill(
                id="report_generation",
                name="Report Generation",
                description="Generate comprehensive reports and summaries",
                tags=["reporting", "documentation", "summary"],
                examples=[
                    "Create monthly performance report",
                    "Generate executive summary",
                    "Produce detailed analysis report"
                ]
            )
        ]
    
    def create_default_agent_card(self) -> AgentCard:
        """Create a default agent card for the orchestrator using A2A SDK AgentCard"""
        config = get_config()

        # Use agent_url from config if available, otherwise fallback to constructed URL
        agent_url = getattr(config, 'agent_url', None)
        if agent_url:
            base_url = agent_url
        else:
            # Fallback to constructing from host and port
            host = config.host if config.host != "0.0.0.0" else "localhost"
            port = config.port
            base_url = f"http://{host}:{port}"

        return AgentCard(
            name=config.name or "EY.ai AG-UI Server Agent",
            description=config.description or "EY.ai AG-UI Server Agent with A2A Protocol and AG-UI streaming support powered by Microsoft Agent Framework",
            version=config.version or "1.0.0",
            url=base_url,
            default_input_modes=["text"],
            default_output_modes=["text"],
            capabilities=AgentCapabilities(
                streaming=True
            ),
            skills=self.base_skills,
            supports_authenticated_extended_card=False
        )
    
    def create_custom_agent_card(self,
                                name: str,
                                description: str,
                                additional_skills: Optional[List[AgentSkill]] = None) -> AgentCard:
        """Create a custom agent card with additional skills using A2A SDK AgentCard"""
        config = get_config()
        all_skills = self.base_skills.copy()
        if additional_skills:
            all_skills.extend(additional_skills)

        # Use agent_url from config if available, otherwise fallback to constructed URL
        agent_url = getattr(config, 'agent_url', None)
        if agent_url:
            base_url = agent_url
        else:
            # Fallback to constructing from host and port
            host = config.host if config.host != "0.0.0.0" else "localhost"
            port = config.port
            base_url = f"http://{host}:{port}"

        return AgentCard(
            name=name,
            description=description,
            version=config.version or "1.0.0",
            url=base_url,
            default_input_modes=["text"],
            default_output_modes=["text"],
            capabilities=AgentCapabilities(
                streaming=True
            ),
            skills=all_skills,
            supports_authenticated_extended_card=False
        )