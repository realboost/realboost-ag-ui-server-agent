"""
AgentFactory: Factory for creating different types of agents
"""

from typing import Optional
from contextvars import ContextVar
import httpx
import logging
from agent_framework import BaseAgent
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework.a2a import A2AAgent
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.types import AgentCard, TransportProtocol
from .orchestrator_models import AgentConfig, AgentType
from .config import get_config

config = get_config()
logger = logging.getLogger(__name__)

# Global ContextVar to store auth token for current request
# This is set by the middleware/handler before the executor runs
request_auth_token: ContextVar[Optional[str]] = ContextVar('request_auth_token', default=None)

class AgentFactory:
    """Factory for creating different types of agents"""
    
    def __init__(self, azure_client: Optional[AzureOpenAIChatClient] = None):
        # Only create Azure client if not explicitly provided (including None)
        if azure_client is False:
            # Explicitly disabled - used for testing
            self.azure_client = None
        elif azure_client is not None:
            # Explicitly provided client
            self.azure_client = azure_client
        else:
            # Not provided - try to create from config
            self.azure_client = self._create_azure_client()
        self._shared_http_client: Optional[httpx.AsyncClient] = None
    
    def _create_azure_client(self) -> Optional[AzureOpenAIChatClient]:
        """Create Azure OpenAI client using configuration settings"""
        azure_config = config.get_azure_openai_client_config()
        
        if not azure_config["endpoint"] or not azure_config["api_key"]:
            logger.warning(
                "Azure OpenAI configuration missing. Agent functionality will be limited. "
                "Please set LLM_ENDPOINT and LLM_KEY environment variables."
            )
            return None
        
        logger.info(f"Creating Azure OpenAI client with deployment: {azure_config['deployment_name']}")
        
        return AzureOpenAIChatClient(
            api_key=azure_config["api_key"],
            endpoint=azure_config["endpoint"],
            api_version=azure_config["api_version"],
            deployment_name=azure_config["deployment_name"]
        )
    
    async def create_agent(self, config: AgentConfig) -> BaseAgent:
        """Create an agent based on configuration"""
        if config.type == AgentType.A2A_AGENT:
            return await self._create_a2a_agent(config)
        elif config.type == AgentType.A2A_HTTP_AGENT:
            return await self._create_a2a_agent(config)
        elif config.type == AgentType.LOCAL_AGENT:
            return await self._create_local_agent(config)
        else:
            raise ValueError(f"Unsupported agent type: {config.type}")
    
    async def _create_a2a_agent(self, config: AgentConfig) -> A2AAgent:
        """Create A2A agent"""
        try:
            if not config.url:
                raise ValueError(f"URL is required for A2A agent '{config.name}'")
                
            # Get shared HTTP client
            client = self._get_or_create_shared_http_client()
            
            # Resolve agent card from remote endpoint
            resolver = A2ACardResolver(base_url=config.url, httpx_client=client)

            card: AgentCard = await resolver.get_agent_card()
            logger.info(f"Retrieved agent card for '{card.name}' from {config.url}")
            logger.info(f"Agent card preferred transport: {card.preferred_transport}")
            logger.info(f"Agent card protocol version: {card.protocol_version}")
            logger.info(f"Agent card URL: {card.url}")
            
            # Determine which URL to use based on configuration
            # a2a_use_agent_card_url=True: use agent card URL (cluster mode) - DEFAULT
            # a2a_use_agent_card_url=False: use config URL (local dev with port-forward)
            use_card_url = get_config().a2a_use_agent_card_url
            
            if use_card_url:
                # Cluster mode - use agent card URL
                agent_url = card.url
                logger.info(f"Using agent card URL: '{agent_url}'")
            else:
                # Local mode - use config URL (typically localhost with port-forward)
                agent_url = config.url
                logger.info(f"Using config URL: '{agent_url}'")
                if card.url and card.url != config.url:
                    logger.info(f"Ignoring agent card URL '{card.url}'")
            
            # Update the card's URL to match what we're actually using
            card.url = agent_url

            return A2AAgent(
                name=config.name,
                id=config.id,
                description=card.description,
                url=agent_url,
                http_client=client,
                client_config=ClientConfig(
                    httpx_client=client
                ),
                agent_card=card,
                transport_protocol=TransportProtocol.http_json
            )
        except Exception as e:
            logger.exception(f"Failed to create A2A agent '{config.name}' for URL {config.url}: {e}")
            raise RuntimeError(f"Could not create A2A agent '{config.name}': {str(e)}") from e
    
    async def _create_local_agent(self, config: AgentConfig) -> BaseAgent:
        """Create local agent"""
        if not self.azure_client:
            raise RuntimeError(
                f"Cannot create local agent '{config.name}': Azure OpenAI client not configured. "
                "Please set LLM_ENDPOINT and LLM_KEY environment variables."
            )
        return self.azure_client.create_agent(
            name=config.name,
            instructions=config.instructions or "You are a helpful AI assistant."
        )
    
    def _get_or_create_shared_http_client(self) -> httpx.AsyncClient:
        """Get or create a shared HTTP client for all A2A communications.
        
        Note: The HTTP client is created per-request to include the current request's auth token.
        The token is retrieved from the request_auth_token ContextVar.
        """
        # Get token from ContextVar - this is set by middleware/handler for each request
        token = request_auth_token.get()
        
        logger.info(f"Creating HTTP client - Token present: {token is not None}")
        if token:
            logger.info(f"Token preview: {token[:50]}..." if len(token) > 50 else f"Token: {token}")
        
        # Configure limits for production use
        limits = httpx.Limits(
            max_keepalive_connections=20,
            max_connections=100,
            keepalive_expiry=30.0
        )
        # Configure timeouts (increased for port-forwarded connections)
        timeout = httpx.Timeout(
            connect=30.0,  # Increased from 5.0 for slow port-forward connections
            read=60.0,     # Increased from 30.0 for agent processing time
            write=30.0,    # Increased from 10.0
            pool=10.0      # Increased from 5.0
        )
        # Configure headers with bearer token if available
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
            logger.info("✅ Auth token included in HTTP client headers")
        else:
            logger.warning("⚠️ No auth token found in request context")
        
        # Create a new client for each request to include the current token
        client = httpx.AsyncClient(
            limits=limits,
            timeout=timeout,
            http2=True,
            headers=headers
        )
        logger.info("Created HTTP client with production configuration")
        return client
    