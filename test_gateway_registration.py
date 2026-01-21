#!/usr/bin/env python3
"""
Test script to verify AgentGateway registration functionality
"""

import asyncio
import logging
from server.orchestrator_service import get_orchestrator_service
from server.config import get_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_registration():
    """Test agent registration with gateway"""
    print("\n" + "=" * 70)
    print("AgentGateway Registration Test")
    print("=" * 70)
    
    # Get config
    config = get_config()
    print(f"\n📋 Configuration:")
    print(f"   Gateway Enabled: {config.gateway_enabled}")
    print(f"   Gateway URL: {config.gateway_url}")
    print(f"   Gateway Namespace: {config.gateway_namespace}")
    print(f"   Register on Startup: {config.gateway_register_on_startup}")
    print(f"   Agent Name: {config.agent_name}")
    print(f"   Agent URL: http://{config.host}:{config.port}")
    
    # Get orchestrator service
    print(f"\n🔧 Initializing orchestrator service...")
    orchestrator = get_orchestrator_service()
    
    try:
        # Initialize (which triggers registration)
        await orchestrator.initialize()
        
        print(f"\n✅ Registration test completed successfully!")
        
        # Check health
        print(f"\n🏥 Checking orchestrator health...")
        health = await orchestrator.health_check()
        print(f"Health status: {health}")
        
        # If gateway is enabled, try to discover agents
        if config.gateway_enabled and orchestrator.gateway_client:
            print(f"\n🔍 Discovering agents via gateway...")
            agents = await orchestrator.discover_agents()
            print(f"Discovered {len(agents)} agents:")
            for agent in agents:
                print(f"   - {agent['name']} ({agent['url']})")
        
    except Exception as e:
        print(f"\n❌ Registration test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        print(f"\n🧹 Cleaning up...")
        await orchestrator.shutdown()
        print(f"✅ Test complete!")

if __name__ == "__main__":
    asyncio.run(test_registration())
