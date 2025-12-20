#!/usr/bin/env python3
"""
EY.ai AG-UI Server Agent - A2A Server Entry Point
Main entry point for the A2A Protocol v0.3.0 compliant server with AG-UI streaming

"""

import argparse
import logging
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from server.a2a_server import run_a2a_server
from server.config import get_config, configure_logging

def parse_args():
    """Parse command line arguments"""
    config = get_config()
    
    parser = argparse.ArgumentParser(description="EY.ai AG-UI Server Agent - A2A Server with AG-UI streaming")
    parser.add_argument("--host", default=config.host, help=f"Host to bind to (default: {config.host})")
    parser.add_argument("--port", type=int, default=config.port, help=f"Port to bind to (default: {config.port})")
    parser.add_argument("--debug", action="store_true", default=config.debug, help="Enable debug mode")
    parser.add_argument("--log-level", default=config.log_level.lower(), 
                       choices=["debug", "info", "warning", "error"], 
                       help=f"Set log level (default: {config.log_level.lower()})")
    
    return parser.parse_args()

if __name__ == "__main__":
    config = get_config()
    configure_logging(config)
    logger = logging.getLogger(__name__)
    
    args = parse_args()
    
    # Set log level from args if provided
    if hasattr(args, 'log_level') and args.log_level:
        log_level = getattr(logging, args.log_level.upper())
        logging.getLogger().setLevel(log_level)
    
    try:
        print("🚀 EY.ai AG-UI Agent Server starting")
        print("🎯 A2A Protocol + AG-UI streaming with Microsoft Agent Framework")
        print("-" * 50)

        # Log configuration loaded from environment
        import json
        nodes_loaded = config.workflow_nodes != "[]"
        edges_loaded = config.workflow_edges != "[]"
        agents_loaded = config.workflow_agent_list != "[]"
        
        logger.info(f"Environment: {config.environment}")
        logger.info(f"Server will be available at: http://{args.host}:{args.port}")
        logger.info(f"Config loaded - WORKFLOW_NODES: {nodes_loaded}, WORKFLOW_EDGES: {edges_loaded}, AGENT_LIST: {agents_loaded}")
        
        # Run the A2A server
        run_a2a_server(
            host=args.host, 
            port=args.port, 
            debug=args.debug
        )
        
    except KeyboardInterrupt:
        logger.info("\n⏹️  Server stopped by user")
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
        sys.exit(1)
