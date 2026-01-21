"""
Orchestrator API Routes
Additional endpoints for orchestrator management and agent discovery
"""

import logging
from starlette.routing import Route
from starlette.responses import JSONResponse

from .orchestrator_service import get_orchestrator_service

logger = logging.getLogger(__name__)


async def orchestrator_agents_handler(request):
    """List all discovered agents via AgentGateway"""
    try:
        orchestrator = get_orchestrator_service()
        agents = await orchestrator.discover_agents()
        
        return JSONResponse({
            "agents": agents,
            "count": len(agents),
            "gateway_enabled": orchestrator.config.gateway_enabled
        })
    except Exception as e:
        logger.exception(f"Failed to discover agents: {e}")
        return JSONResponse({
            "error": str(e),
            "agents": [],
            "count": 0
        }, status_code=500)


async def orchestrator_agent_card_handler(request):
    """Get agent card for a specific agent"""
    agent_name = request.path_params.get("agent_name")
    
    try:
        orchestrator = get_orchestrator_service()
        card = await orchestrator.get_agent_card(agent_name)
        
        if card is None:
            return JSONResponse({
                "error": f"Agent '{agent_name}' not found"
            }, status_code=404)
        
        return JSONResponse(card)
    except Exception as e:
        logger.exception(f"Failed to get agent card for '{agent_name}': {e}")
        return JSONResponse({
            "error": str(e)
        }, status_code=500)


async def orchestrator_health_handler(request):
    """Check orchestrator and gateway health"""
    try:
        orchestrator = get_orchestrator_service()
        health = await orchestrator.health_check()
        
        status_code = 200 if health.get("orchestrator") == "healthy" else 503
        
        return JSONResponse(health, status_code=status_code)
    except Exception as e:
        logger.exception(f"Health check failed: {e}")
        return JSONResponse({
            "orchestrator": "unhealthy",
            "gateway": "unknown",
            "error": str(e)
        }, status_code=503)


# Route definitions
orchestrator_routes = [
    Route("/api/orchestrator/agents", orchestrator_agents_handler, methods=["GET"]),
    Route("/api/orchestrator/agents/{agent_name}/card", orchestrator_agent_card_handler, methods=["GET"]),
    Route("/api/orchestrator/health", orchestrator_health_handler, methods=["GET"]),
]
