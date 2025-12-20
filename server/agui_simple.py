"""
Simplified AG-UI Protocol Endpoint
Real-time streaming chat interface without workflow orchestration
"""

import logging
import uuid
import json
import asyncio
from typing import List, Dict
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from starlette.responses import Response

from .simple_rag_agent import SimpleRAGAgent

logger = logging.getLogger(__name__)


async def agui_handler(request: Request):
    """
    AG-UI Protocol endpoint handler - streaming chat interface
    
    Handles POST requests with AG-UI protocol messages and returns streaming responses
    Compatible with CopilotKit and other AG-UI clients
    """
    try:
        # Parse request body
        body = await request.json()
        messages = body.get("messages", [])
        thread_id = body.get("threadId") or body.get("thread_id") or str(uuid.uuid4())
        run_id = body.get("runId") or body.get("run_id") or str(uuid.uuid4())
        
        # Validate messages
        if not messages:
            return StreamingResponse(
                content=json.dumps({"error": "No messages provided"}),
                media_type="application/json",
                status_code=400
            )
        
        logger.info(f"🎨 AG-UI request: thread_id={thread_id}, messages={len(messages)}")
        
        # Create RAG agent
        agent = SimpleRAGAgent()
        
        async def event_generator():
            """Generate Server-Sent Events (SSE) for AG-UI protocol"""
            try:
                # Send run started event
                yield f'event: run_started\ndata: {json.dumps({"threadId": thread_id, "runId": run_id})}\n\n'
                
                # Generate a message ID for the assistant's response
                message_id = str(uuid.uuid4())
                
                # Send text message start event
                yield f'event: text_message_start\ndata: {json.dumps({"messageId": message_id, "role": "assistant"})}\n\n'
                
                # Stream response from RAG agent
                async for chunk in agent.stream_response(messages):
                    # Send text content event
                    yield f'event: text_message_content\ndata: {json.dumps({"messageId": message_id, "delta": chunk})}\n\n'
                
                # Send text message end event
                yield f'event: text_message_end\ndata: {json.dumps({"messageId": message_id})}\n\n'
                
                # Send run finished event
                yield f'event: run_finished\ndata: {json.dumps({"threadId": thread_id, "runId": run_id})}\n\n'
                
            except Exception as e:
                logger.error(f"Error in AG-UI event generator: {str(e)}")
                yield f'event: error\ndata: {json.dumps({"error": str(e)})}\n\n'
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                "Access-Control-Allow-Origin": "*"
            }
        )
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in AG-UI request: {str(e)}")
        return StreamingResponse(
            content=json.dumps({"error": "Invalid JSON", "details": str(e)}),
            media_type="application/json",
            status_code=400
        )
    except Exception as e:
        logger.error(f"❌ AG-UI endpoint error: {str(e)}")
        return StreamingResponse(
            content=json.dumps({"error": str(e)}),
            media_type="application/json",
            status_code=500
        )


async def agui_options_handler(request: Request):
    """Handle OPTIONS requests for CORS preflight"""
    return Response(
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Accept, Authorization",
            "Access-Control-Max-Age": "86400"
        }
    )


def add_agui_endpoint(app: FastAPI) -> None:
    """
    Add AG-UI protocol endpoint to the FastAPI application
    
    Args:
        app: FastAPI application instance
    """
    # Add POST endpoint for AG-UI streaming
    app.add_route("/agui", agui_handler, methods=["POST"])
    
    # Add OPTIONS endpoint for CORS
    app.add_route("/agui", agui_options_handler, methods=["OPTIONS"])
    
    logger.info("✅ AG-UI endpoint added at /agui (POST + OPTIONS)")


def get_agui_info() -> dict:
    """
    Get information about the AG-UI endpoint
    
    Returns:
        Dictionary with AG-UI endpoint information
    """
    return {
        "available": True,
        "endpoint": "/agui",
        "protocol": "AG-UI Protocol",
        "description": "Streaming chat interface compatible with CopilotKit and other AG-UI clients",
        "features": [
            "Real-time streaming via Server-Sent Events (SSE)",
            "Standardized AG-UI Protocol message format",
            "Thread management for conversation context",
            "Direct Azure OpenAI integration"
        ]
    }
