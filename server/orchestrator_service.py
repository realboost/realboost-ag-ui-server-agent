"""
Orchestrator Service
Main orchestration service that integrates workflow execution with AgentGateway
"""

import json
import logging
from typing import Dict, List, Optional, Any
from agent_framework.azure import AzureOpenAIChatClient

from .workflow_orchestrator import DynamicOrchestrator
from .gateway_client import AgentGatewayClient
from .agent_factory import AgentFactory
from .orchestrator_models import (
    WorkflowDefinition,
    AgentConfig,
    ExecutionConfig,
    EdgeConfig,
    NodeConfig,
    AgentType,
    ExecutionPattern
)
from .config import get_config

logger = logging.getLogger(__name__)


class OrchestratorService:
    """
    Main orchestration service that coordinates:
    - Workflow execution
    - Agent discovery via AgentGateway
    - A2A agent communication
    - Azure OpenAI integration
    """
    
    def __init__(self):
        self.config = get_config()
        self.gateway_client: Optional[AgentGatewayClient] = None
        self.agent_factory: Optional[AgentFactory] = None
        self.orchestrator: Optional[DynamicOrchestrator] = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize the orchestrator service with gateway integration"""
        if self._initialized:
            return
        
        logger.info("Initializing Orchestrator Service...")
        
        # Initialize AgentGateway client if enabled
        if self.config.gateway_enabled:
            logger.info("=" * 60)
            logger.info("🌉 AgentGateway Integration")
            logger.info("=" * 60)
            logger.info(f"Gateway URL: {self.config.gateway_url}")
            logger.info(f"Namespace: {self.config.gateway_namespace}")
            logger.info(f"Auto-register: {self.config.gateway_register_on_startup}")
            
            self.gateway_client = AgentGatewayClient(
                gateway_url=self.config.gateway_url,
                namespace=self.config.gateway_namespace,
                auth_token=self.config.gateway_auth_token
            )
            
            # Test gateway connection
            try:
                logger.info(f"Testing connection to AgentGateway at {self.config.gateway_url}...")
                
                # Try to connect to gateway UI
                import httpx
                try:
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        response = await client.get(f"{self.config.gateway_url}/ui/")
                        if response.status_code == 200:
                            logger.info(f"✅ AgentGateway UI accessible at {self.config.gateway_url}/ui/")
                        else:
                            logger.warning(f"⚠️ AgentGateway UI returned status {response.status_code}")
                except Exception as ui_error:
                    logger.warning(f"⚠️ Could not connect to AgentGateway UI: {ui_error}")
                    
            except Exception as e:
                logger.error(f"❌ AgentGateway connection failed: {e}")
                logger.error(f"Gateway URL attempted: {self.config.gateway_url}")
                logger.warning("Continuing without gateway integration")
                self.gateway_client = None
            
            logger.info("=" * 60)
        else:
            logger.info("⏭️  AgentGateway integration disabled (GATEWAY_ENABLED=false)")
        
        # Create Azure OpenAI client if configured
        azure_client = None
        if self.config.llm_endpoint and self.config.llm_key:
            logger.info("Creating Azure OpenAI client...")
            azure_client = AzureOpenAIChatClient(
                api_key=self.config.llm_key,
                endpoint=self.config.llm_endpoint,
                api_version=self.config.llm_version,
                deployment_name=self.config.llm_deployment_name
            )
        
        # Create agent factory with gateway support
        self.agent_factory = AgentFactory(
            azure_client=azure_client,
            gateway_client=self.gateway_client
        )
        
        # Create orchestrator
        if self.agent_factory:
            self.orchestrator = DynamicOrchestrator(self.agent_factory)
        else:
            logger.warning("Agent factory not created, skipping orchestrator initialization")
        
        # Load workflow definition from configuration if available
        if self.config.workflow_nodes and self.config.workflow_nodes != "[]":
            logger.info("Loading workflow from configuration...")
            try:
                workflow = self._load_workflow_from_config()
                logger.info(f"Workflow loaded: {workflow.name} with {len(workflow.agents)} agents")
            except Exception as e:
                logger.warning(f"Failed to load workflow from config: {e}")
        
        self._initialized = True
        logger.info("✅ Orchestrator Service initialized")
        
        # Register with gateway as FINAL step after everything is initialized
        if self.config.gateway_enabled and self.config.gateway_register_on_startup and self.gateway_client:
            logger.info("\n" + "=" * 70)
            logger.info("🌉 Final Step: Registering with AgentGateway")
            logger.info("=" * 70)
            await self._register_with_gateway()
    
    async def _register_with_gateway(self):
        """
        Automatically register with AgentGateway using config file and agentgateway command
        
        This method:
        1. Generates a temporary gateway config with this agent as backend
        2. Uses 'agentgateway' command to apply the configuration
        3. Falls back to displaying manual instructions if command not available
        """
        if not self.gateway_client:
            logger.warning("Gateway client not initialized, skipping registration")
            return
        
        try:
            # Import here to avoid circular dependency
            from .card_factory import CardFactory
            import yaml
            import tempfile
            import subprocess
            import shutil
            from pathlib import Path
            from urllib.parse import urlparse
            
            # Create agent card
            logger.info("📄 Preparing agent backend registration...")
            card_factory = CardFactory()
            agent_card_obj = card_factory.create_default_agent_card()
            
            # Determine agent URL (use config or construct from host/port)
            agent_url = agent_card_obj.url
            if not agent_url or agent_url == "":
                agent_url = f"http://{self.config.host}:{self.config.port}"
            
            # Parse URL to get host and port
            parsed_url = urlparse(agent_url)
            backend_host = parsed_url.hostname or "localhost"
            backend_port = parsed_url.port or self.config.port
            
            agent_name = self.config.agent_name.lower().replace(" ", "-")
            
            # Generate AgentGateway config with Kubernetes Service metadata
            # Following kgateway.dev pattern with appProtocol annotation
            gateway_config = {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {
                    "name": self.config.k8s_service_name,
                    "namespace": self.config.k8s_namespace,
                    "labels": {
                        "app.kubernetes.io/name": self.config.k8s_service_name,
                        "app.kubernetes.io/component": self.config.k8s_component,
                        "app.kubernetes.io/version": self.config.k8s_app_version,
                        "app.kubernetes.io/managed-by": self.config.k8s_managed_by,
                        "app.kubernetes.io/part-of": self.config.k8s_service_name
                    }
                },
                "spec": {
                    "type": "ClusterIP",
                    "ports": [
                        {
                            "name": "http",
                            "port": 80,
                            "targetPort": backend_port,
                            "protocol": "TCP",
                            "appProtocol": "kgateway.dev/a2a"  # Key annotation for kgateway
                        }
                    ],
                    "selector": {
                        "app.kubernetes.io/name": self.config.k8s_service_name
                    }
                }
            }
            
            # Create gateway config for local development
            # For local: simple host backend (agentgateway standard format)
            # For Kubernetes: Service with appProtocol annotation (kgateway discovery)
            local_gateway_config = {
                "binds": [
                    {
                        "port": 3000,  # Gateway listener port
                        "listeners": [
                            {
                                "routes": [
                                    {
                                        "policies": {
                                            "a2a": {}  # Mark as A2A traffic
                                        },
                                        "backends": [
                                            {
                                                "host": f"{backend_host}:{backend_port}"
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
            
            # Check if agentgateway command is available
            agentgateway_cmd = shutil.which("agentgateway")
            
            if agentgateway_cmd:
                logger.info("✅ Found agentgateway command at: " + agentgateway_cmd)
                logger.info("🔄 Attempting automatic registration via agentgateway command...")
                
                try:
                    # Create persistent config files in project directory
                    from pathlib import Path
                    project_root = Path(__file__).parent.parent
                    
                    # Write Kubernetes Service definition
                    k8s_service_file = project_root / "gateway-service.yaml"
                    with open(k8s_service_file, 'w') as f:
                        yaml.dump(gateway_config, f, default_flow_style=False, sort_keys=False)
                    logger.info(f"📝 Created Kubernetes Service definition: {k8s_service_file}")
                    
                    # Write local gateway config for agentgateway command
                    config_file = project_root / "gateway-config.yaml"
                    with open(config_file, 'w') as f:
                        yaml.dump(local_gateway_config, f, default_flow_style=False, sort_keys=False)
                    
                    logger.info(f"📝 Created gateway config: {config_file}")
                    logger.info(f"🚀 Executing: agentgateway -f {config_file}")
                    
                    # Run agentgateway command to apply config
                    # Note: This will start agentgateway in the background
                    result = subprocess.Popen(
                        [agentgateway_cmd, "-f", str(config_file)],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        start_new_session=True  # Detach from parent process
                    )
                    
                    # Wait a moment to see if it starts successfully
                    import asyncio
                    await asyncio.sleep(3)
                    
                    # Check if process is still running
                    if result.poll() is None:
                        logger.info("=" * 70)
                        logger.info("🎉 AgentGateway started with backend configuration!")
                        logger.info("=" * 70)
                        logger.info(f"✅ Service: {self.config.k8s_service_name}")
                        logger.info(f"✅ Namespace: {self.config.k8s_namespace}")
                        logger.info(f"✅ Backend: {backend_host}:{backend_port}")
                        logger.info(f"✅ Gateway Listener: http://localhost:3000")
                        logger.info(f"✅ Gateway UI: {self.config.gateway_url}/ui/")
                        logger.info(f"✅ Local config: {config_file}")
                        logger.info(f"✅ K8s Service: {k8s_service_file}")
                        logger.info(f"\n💡 Test the setup:")
                        logger.info(f"   curl http://localhost:3000/.well-known/agent.json")
                        logger.info(f"\n💡 Deploy to Kubernetes:")
                        logger.info(f"   kubectl apply -f {k8s_service_file}")
                        logger.info(f"\n💡 Stop gateway:")
                        logger.info(f"   pkill agentgateway")
                        logger.info("=" * 70)
                        return
                    else:
                        stderr = result.stderr.read().decode() if result.stderr else ""
                        logger.warning(f"⚠️ agentgateway process exited: {stderr}")
                        logger.info(f"Config file saved at: {config_file}")
                        logger.info(f"You can manually start with: agentgateway -f {config_file}")
                        
                except Exception as cmd_error:
                    logger.warning(f"⚠️ Failed to start agentgateway: {cmd_error}")
                    if 'config_file' in locals():
                        logger.info(f"Config file saved at: {config_file}")
                        logger.info(f"You can manually start with: agentgateway -f {config_file}")
            else:
                logger.warning("⚠️ 'agentgateway' command not found in PATH")
                logger.info("   Install it from: https://agentgateway.dev/docs/quickstart/#binary")
            
            # Fallback: Display configuration for manual setup
            logger.info("\n📝 Manual configuration required:")
            logger.info("=" * 70)
            logger.info("✅ AgentGateway Configuration Generated")
            logger.info("=" * 70)
            
            # Save configurations to files
            from pathlib import Path
            project_root = Path(__file__).parent.parent
            
            k8s_service_file = project_root / "gateway-service.yaml"
            with open(k8s_service_file, 'w') as f:
                yaml.dump(gateway_config, f, default_flow_style=False, sort_keys=False)
            
            config_file = project_root / "gateway-config.yaml"
            with open(config_file, 'w') as f:
                yaml.dump(local_gateway_config, f, default_flow_style=False, sort_keys=False)
            
            logger.info(f"\n📦 Kubernetes Service Definition (kgateway):")
            logger.info(f"  File: {k8s_service_file}")
            logger.info(f"  Deploy: kubectl apply -f {k8s_service_file}")
            logger.info("\n" + "─" * 70)
            logger.info(yaml.dump(gateway_config, default_flow_style=False, sort_keys=False))
            logger.info("─" * 70)
            
            logger.info(f"\n🔧 Local Development (agentgateway):")
            logger.info(f"  File: {config_file}")
            logger.info(f"  Run: agentgateway -f {config_file}")
            logger.info("\n" + "─" * 70)
            logger.info(yaml.dump(local_gateway_config, default_flow_style=False, sort_keys=False))
            logger.info("─" * 70)
            
            logger.info(f"\nAgent Details:")
            logger.info(f"  Service: {self.config.k8s_service_name}")
            logger.info(f"  Namespace: {self.config.k8s_namespace}")
            logger.info(f"  Backend: {backend_host}:{backend_port}")
            logger.info(f"  Protocol: A2A (appProtocol: kgateway.dev/a2a)")
            logger.info("=" * 70)
            
        except Exception as e:
            logger.error(f"❌ Failed to register with gateway: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
    
    def _load_workflow_from_config(self) -> WorkflowDefinition:
        """Load workflow definition from environment configuration"""
        try:
            # Parse nodes from config
            nodes_data = json.loads(self.config.workflow_nodes)
            nodes = [NodeConfig(**node) for node in nodes_data]
            
            # Parse edges from config
            edges_data = json.loads(self.config.workflow_edges)
            edges = [EdgeConfig(**edge) for edge in edges_data]
            
            # Parse agent list from config
            agent_list_data = json.loads(self.config.workflow_agent_list)
            
            # Create agent configs from agent list
            agents = []
            for agent_data in agent_list_data:
                agent_config = AgentConfig(
                    id=agent_data.get("agentName", agent_data.get("id")),
                    name=agent_data.get("agentName", agent_data.get("name")),
                    type=AgentType.A2A_AGENT,
                    url=agent_data.get("agentUrl"),
                    description=agent_data.get("description", ""),
                    metadata={
                        "use_gateway": self.config.gateway_enabled and self.config.gateway_discovery_enabled
                    }
                )
                agents.append(agent_config)
            
            # Determine execution pattern based on edges and nodes
            pattern = ExecutionPattern.CUSTOM if len(edges) > len(agents) else ExecutionPattern.SEQUENTIAL
            
            # Create workflow definition
            workflow = WorkflowDefinition(
                name="Gateway Orchestrator Workflow",
                version="1.0",
                description="Workflow orchestrator with AgentGateway integration",
                agents=agents,
                execution=ExecutionConfig(
                    pattern=pattern,
                    edges=edges,
                    nodes=nodes,
                    timeout=300
                )
            )
            
            return workflow
            
        except Exception as e:
            logger.exception(f"Failed to load workflow from configuration: {e}")
            raise
    
    async def execute_workflow(
        self,
        input_message: str,
        workflow: Optional[WorkflowDefinition] = None,
        streaming: bool = False
    ) -> Any:
        """
        Execute a workflow
        
        Args:
            input_message: Input message for the workflow
            workflow: Optional workflow definition (uses config if not provided)
            streaming: Whether to stream results
            
        Returns:
            Workflow execution results
        """
        if not self._initialized:
            await self.initialize()
        
        # Use provided workflow or load from config
        if workflow is None:
            workflow = self._load_workflow_from_config()
        
        logger.info(f"Executing workflow: {workflow.name}")
        
        if streaming:
            # Return async generator for streaming
            return self.orchestrator.execute_workflow_stream(workflow, input_message)
        else:
            # Execute and return final result
            result = await self.orchestrator.execute_workflow(workflow, input_message)
            return result
    
    async def discover_agents(self) -> List[Dict[str, Any]]:
        """
        Discover all available agents via AgentGateway
        
        Returns:
            List of agent information dictionaries
        """
        if not self._initialized:
            await self.initialize()
        
        if not self.gateway_client:
            logger.warning("Gateway not available for agent discovery")
            return []
        
        try:
            agents = await self.gateway_client.discover_agents()
            return [
                {
                    "name": agent.name,
                    "namespace": agent.namespace,
                    "url": agent.full_url,
                    "agent_card_url": agent.agent_card_endpoint
                }
                for agent in agents
            ]
        except Exception as e:
            logger.exception(f"Failed to discover agents: {e}")
            return []
    
    async def get_agent_card(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """
        Get agent card for a specific agent
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Agent card as dictionary or None
        """
        if not self._initialized:
            await self.initialize()
        
        if not self.gateway_client:
            logger.warning("Gateway not available for agent card retrieval")
            return None
        
        try:
            agent_card = await self.gateway_client.get_agent_card(agent_name)
            return {
                "name": agent_card.name,
                "description": agent_card.description,
                "url": agent_card.url,
                "protocol_version": agent_card.protocol_version,
                "capabilities": agent_card.capabilities,
                "skills": agent_card.skills
            }
        except Exception as e:
            logger.exception(f"Failed to get agent card for '{agent_name}': {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check health of orchestrator service and gateway connection
        
        Returns:
            Health status dictionary
        """
        if not self._initialized:
            await self.initialize()
        
        status = {
            "orchestrator": "healthy",
            "gateway": "not_configured",
            "agents_discovered": 0
        }
        
        if self.gateway_client:
            try:
                agents = await self.gateway_client.discover_agents()
                status["gateway"] = "healthy"
                status["agents_discovered"] = len(agents)
            except Exception as e:
                status["gateway"] = "unhealthy"
                status["gateway_error"] = str(e)
        
        return status
    
    async def shutdown(self):
        """Cleanup orchestrator resources and unregister from gateway"""
        logger.info("Shutting down Orchestrator Service...")
        
        # Unregister from gateway if registered
        if self.gateway_client and self.config.gateway_register_on_startup:
            try:
                agent_name = self.config.agent_name.lower().replace(" ", "-")
                await self.gateway_client.unregister_agent(agent_name)
                logger.info(f"🌉 Agent '{agent_name}' unregistered from gateway")
            except Exception as e:
                logger.warning(f"Failed to unregister from gateway: {e}")
        
        # Close gateway client
        if self.gateway_client:
            await self.gateway_client.close()
        
        logger.info("✅ Orchestrator Service shutdown complete")


# Global orchestrator service instance
_orchestrator_service: Optional[OrchestratorService] = None


def get_orchestrator_service() -> OrchestratorService:
    """Get or create the global orchestrator service instance"""
    global _orchestrator_service
    if _orchestrator_service is None:
        _orchestrator_service = OrchestratorService()
    return _orchestrator_service
