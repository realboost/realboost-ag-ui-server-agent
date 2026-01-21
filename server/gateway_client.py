"""
AgentGateway Client
Provides integration with the AgentGateway (kgateway) for A2A agent discovery and routing
"""

import httpx
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from a2a.types import AgentCard, TransportProtocol

logger = logging.getLogger(__name__)


@dataclass
class GatewayAgentInfo:
    """Information about an agent registered in the gateway"""
    name: str
    namespace: str
    base_url: str
    agent_card_url: str
    send_message_path: str = "v1/message:send"
    tasks_path: str = "v1/tasks"
    
    @property
    def full_url(self) -> str:
        """Get the full agent URL"""
        return f"{self.base_url}"
    
    @property
    def agent_card_endpoint(self) -> str:
        """Get the agent card endpoint"""
        return f"{self.base_url}/.well-known/agent-card.json"


class AgentGatewayClient:
    """
    Client for interacting with the AgentGateway (.NET service)
    
    The AgentGateway provides:
    - Agent discovery and registration
    - Unified routing to A2A agents
    - Load balancing and health checking
    - MCP server integration
    """
    
    def __init__(
        self,
        gateway_url: str,
        namespace: str = "default",
        http_client: Optional[httpx.AsyncClient] = None,
        auth_token: Optional[str] = None
    ):
        """
        Initialize AgentGateway client
        
        Args:
            gateway_url: Base URL of the AgentGateway service
            namespace: Kubernetes namespace for agents (default: "default")
            http_client: Optional httpx client (will create one if not provided)
            auth_token: Optional bearer token for authentication
        """
        self.gateway_url = gateway_url.rstrip('/')
        self.namespace = namespace
        self.auth_token = auth_token
        
        # Create or use provided HTTP client
        if http_client:
            self._http_client = http_client
            self._owns_client = False
        else:
            headers = {}
            if auth_token:
                headers["Authorization"] = f"Bearer {auth_token}"
            
            self._http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers=headers,
                http2=True
            )
            self._owns_client = True
        
        logger.info(f"AgentGateway client initialized for: {gateway_url}")
    
    async def discover_agents(self) -> List[GatewayAgentInfo]:
        """
        Discover all agents registered in the gateway
        
        Returns:
            List of GatewayAgentInfo objects
        """
        try:
            # Call the gateway's agent discovery endpoint
            # Assuming the gateway exposes: GET /api/agents
            response = await self._http_client.get(
                f"{self.gateway_url}/api/agents",
                params={"namespace": self.namespace}
            )
            response.raise_for_status()
            
            agents_data = response.json()
            agents = []
            
            for agent_data in agents_data:
                agent = GatewayAgentInfo(
                    name=agent_data["name"],
                    namespace=agent_data.get("namespace", self.namespace),
                    base_url=agent_data["baseUrl"],
                    agent_card_url=agent_data.get("agentCardUrl", f"{agent_data['baseUrl']}/.well-known/agent-card.json"),
                    send_message_path=agent_data.get("sendMessagePath", "v1/message:send"),
                    tasks_path=agent_data.get("tasksPath", "v1/tasks")
                )
                agents.append(agent)
            
            logger.info(f"Discovered {len(agents)} agents from gateway")
            return agents
            
        except httpx.HTTPError as e:
            logger.error(f"Failed to discover agents from gateway: {e}")
            raise RuntimeError(f"Agent discovery failed: {str(e)}") from e
    
    async def get_agent_card(self, agent_name: str) -> AgentCard:
        """
        Get the A2A agent card for a specific agent through the gateway
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            AgentCard object
        """
        try:
            # Get agent info first
            agents = await self.discover_agents()
            agent_info = next((a for a in agents if a.name == agent_name), None)
            
            if not agent_info:
                raise ValueError(f"Agent '{agent_name}' not found in gateway")
            
            # Fetch the agent card
            response = await self._http_client.get(agent_info.agent_card_endpoint)
            response.raise_for_status()
            
            card_data = response.json()
            
            # Convert to AgentCard
            agent_card = AgentCard(
                name=card_data.get("name", agent_name),
                description=card_data.get("description", ""),
                url=agent_info.full_url,
                protocol_version=card_data.get("protocol_version", "v0.3.0"),
                preferred_transport=TransportProtocol(card_data.get("preferred_transport", "http_json")),
                capabilities=card_data.get("capabilities", {}),
                skills=card_data.get("skills", [])
            )
            
            logger.info(f"Retrieved agent card for '{agent_name}' from gateway")
            return agent_card
            
        except httpx.HTTPError as e:
            logger.error(f"Failed to get agent card for '{agent_name}': {e}")
            raise RuntimeError(f"Failed to get agent card: {str(e)}") from e
    
    async def route_to_agent(
        self,
        agent_name: str,
        endpoint: str,
        method: str = "POST",
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> httpx.Response:
        """
        Route a request to an agent through the gateway
        
        Args:
            agent_name: Name of the target agent
            endpoint: API endpoint path (e.g., "/invoke", "/tasks/123")
            method: HTTP method (default: POST)
            data: JSON payload
            params: Query parameters
            
        Returns:
            httpx.Response object
        """
        try:
            # Route through gateway
            # Gateway pattern: /api/agents/{agent_name}{endpoint}
            url = f"{self.gateway_url}/api/agents/{agent_name}{endpoint}"
            
            logger.info(f"Routing {method} request to agent '{agent_name}' via gateway: {url}")
            
            response = await self._http_client.request(
                method=method,
                url=url,
                json=data,
                params=params
            )
            response.raise_for_status()
            
            return response
            
        except httpx.HTTPError as e:
            logger.error(f"Failed to route request to agent '{agent_name}': {e}")
            raise RuntimeError(f"Agent routing failed: {str(e)}") from e
    
    async def register_agent(
        self,
        agent_name: str,
        agent_url: str,
        agent_card: Dict[str, Any],
        agent_type: str = "a2a",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Register this agent with the AgentGateway
        
        This creates a configuration in the gateway that manages A2A, MCP, and LLM settings.
        
        Args:
            agent_name: Unique name for this agent
            agent_url: Base URL where this agent is accessible
            agent_card: Agent card dictionary (A2A format)
            agent_type: Type of agent (a2a, mcp, hybrid)
            tags: Optional tags for categorization
            metadata: Optional additional metadata
            
        Returns:
            Registration response from gateway
        """
        try:
            registration_payload = {
                "name": agent_name,
                "namespace": self.namespace,
                "baseUrl": agent_url,
                "type": agent_type,
                "agentCard": agent_card,
                "endpoints": {
                    "agentCard": "/.well-known/agent-card.json",
                    "messageSend": "/v1/message:send",
                    "tasks": "/v1/tasks",
                    "agui": "/agui"
                },
                "tags": tags or [],
                "metadata": metadata or {},
                "healthCheck": {
                    "enabled": True,
                    "endpoint": "/health",
                    "interval": 30
                }
            }
            
            endpoint = f"{self.gateway_url}/api/agents/register"
            logger.info(f"🔄 Sending registration request to: {endpoint}")
            logger.debug(f"Registration payload: {registration_payload}")
            
            response = await self._http_client.post(
                endpoint,
                json=registration_payload,
                timeout=httpx.Timeout(10.0)
            )
            
            logger.info(f"Gateway response status: {response.status_code}")
            
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"✅ Agent '{agent_name}' backend successfully registered with gateway")
            logger.debug(f"Registration response: {result}")
            
            return result
            
        except httpx.ConnectError as e:
            logger.error(f"❌ Cannot connect to AgentGateway at {self.gateway_url}")
            logger.error(f"Connection error: {e}")
            logger.error("Make sure the AgentGateway is running on port 15000")
            raise RuntimeError(f"AgentGateway connection failed: {str(e)}") from e
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ Gateway returned error status: {e.response.status_code}")
            logger.error(f"Gateway response: {e.response.text}")
            raise RuntimeError(f"Agent registration failed: {str(e)}") from e
        except httpx.TimeoutException as e:
            logger.error(f"❌ Gateway request timed out after 10 seconds")
            logger.error(f"Timeout error: {e}")
            raise RuntimeError(f"Agent registration timeout: {str(e)}") from e
        except Exception as e:
            logger.error(f"❌ Unexpected error during registration: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            raise RuntimeError(f"Agent registration failed: {str(e)}") from e
    
    async def unregister_agent(self, agent_name: str) -> bool:
        """
        Unregister this agent from the AgentGateway
        
        Args:
            agent_name: Name of the agent to unregister
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Unregistering agent '{agent_name}' from gateway")
            
            response = await self._http_client.delete(
                f"{self.gateway_url}/api/agents/{agent_name}",
                params={"namespace": self.namespace}
            )
            response.raise_for_status()
            
            logger.info(f"✅ Agent '{agent_name}' successfully unregistered from gateway")
            return True
            
        except httpx.HTTPError as e:
            logger.warning(f"Failed to unregister agent from gateway: {e}")
            return False
    
    async def check_agent_health(self, agent_name: str) -> bool:
        """
        Check if an agent is healthy through the gateway
        
        Args:
            agent_name: Name of the agent to check
            
        Returns:
            True if agent is healthy, False otherwise
        """
        try:
            response = await self._http_client.get(
                f"{self.gateway_url}/api/agents/{agent_name}/health"
            )
            return response.status_code == 200
        except httpx.HTTPError:
            return False
    
    async def close(self):
        """Close the HTTP client if we own it"""
        if self._owns_client and self._http_client:
            await self._http_client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()


class GatewayAgentFactory:
    """
    Factory for creating A2A agents that route through the AgentGateway
    
    This extends the standard AgentFactory to use gateway-based discovery
    """
    
    def __init__(self, gateway_client: AgentGatewayClient):
        self.gateway_client = gateway_client
        self._agent_cache: Dict[str, GatewayAgentInfo] = {}
    
    async def discover_and_cache_agents(self):
        """Discover all agents and cache their information"""
        agents = await self.gateway_client.discover_agents()
        for agent in agents:
            self._agent_cache[agent.name] = agent
        logger.info(f"Cached {len(agents)} agents from gateway")
    
    async def get_agent_url(self, agent_name: str) -> str:
        """
        Get the URL for an agent (with caching)
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Full agent URL
        """
        if agent_name not in self._agent_cache:
            await self.discover_and_cache_agents()
        
        if agent_name not in self._agent_cache:
            raise ValueError(f"Agent '{agent_name}' not found in gateway")
        
        return self._agent_cache[agent_name].full_url
    
    async def create_gateway_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """
        Create an agent configuration that routes through the gateway
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Agent configuration dictionary
        """
        agent_url = await self.get_agent_url(agent_name)
        agent_card = await self.gateway_client.get_agent_card(agent_name)
        
        return {
            "id": agent_name,
            "name": agent_card.name,
            "type": "a2a_agent",
            "url": agent_url,
            "description": agent_card.description,
            "timeout": 60,
            "retry_count": 3,
            "metadata": {
                "gateway_routed": True,
                "namespace": self.gateway_client.namespace,
                "protocol_version": agent_card.protocol_version
            }
        }
