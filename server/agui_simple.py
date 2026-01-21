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
from .mock_agent import MockAgent
import os

logger = logging.getLogger(__name__)

# Check if we should use mock mode (no Azure OpenAI required)
USE_MOCK_AGENT = os.getenv('USE_MOCK_AGENT', 'true').lower() == 'true'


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
        
        # Create agent (mock or real)
        if USE_MOCK_AGENT:
            agent = MockAgent()
            logger.info("🎭 Using Mock Agent (no API required)")
        else:
            agent = SimpleRAGAgent()
            logger.info("🤖 Using Real Agent (Azure OpenAI)")
        
        async def event_generator():
            """Generate Server-Sent Events (SSE) for AG-UI protocol"""
            try:
                # Send run started event
                yield f'event: run_started\ndata: {json.dumps({"threadId": thread_id, "runId": run_id})}\n\n'
                
                # Generate a message ID for the assistant's response
                message_id = str(uuid.uuid4())
                
                # Stream response from RAG agent
                response_chunks = []
                async for chunk in agent.stream_response(messages):
                    if chunk is not None:  # Skip None chunks
                        response_chunks.append(chunk)
                
                # Check if we got any response (None means no text should be shown)
                response_text = ''.join(response_chunks) if response_chunks else None
                
                # Only send text message events if we have text to send
                if response_text and response_text.strip():
                    # Send text message start event
                    yield f'event: text_message_start\ndata: {json.dumps({"messageId": message_id, "role": "assistant"})}\n\n'
                    
                    # Send text content event
                    yield f'event: text_message_content\ndata: {json.dumps({"messageId": message_id, "delta": response_text})}\n\n'
                    
                    # Send text message end event
                    yield f'event: text_message_end\ndata: {json.dumps({"messageId": message_id})}\n\n'
                
                # Check if we should generate a widget (for mock agent)
                if USE_MOCK_AGENT:
                    user_msg = messages[-1]["content"].lower() if messages else ""
                    widget_data = None
                    
                    if "weather" in user_msg or "☀️" in user_msg:
                        widget_data = {
                            "type": "weather",
                            "data": {
                                "location": "Austin, TX",
                                "temperature": 72,
                                "condition": "Sunny",
                                "humidity": 45,
                                "windSpeed": 8,
                                "feelsLike": 70
                            }
                        }
                    elif "chart" in user_msg or "📊" in user_msg:
                        widget_data = {
                            "type": "chart",
                            "data": {
                                "title": "Sales Performance",
                                "subtitle": "Monthly revenue and profit trends",
                                "variant": "line",
                                "data": [
                                    {"month": "Jan", "revenue": 65000, "profit": 22000, "expenses": 43000},
                                    {"month": "Feb", "revenue": 59000, "profit": 19000, "expenses": 40000},
                                    {"month": "Mar", "revenue": 80000, "profit": 28000, "expenses": 52000},
                                    {"month": "Apr", "revenue": 81000, "profit": 29000, "expenses": 52000},
                                    {"month": "May", "revenue": 95000, "profit": 35000, "expenses": 60000},
                                    {"month": "Jun", "revenue": 103000, "profit": 41000, "expenses": 62000}
                                ],
                                "summary": {
                                    "totalRevenue": 483000,
                                    "totalProfit": 174000,
                                    "growth": 58
                                }
                            }
                        }
                    elif "stats" in user_msg or "📈" in user_msg:
                        widget_data = {
                            "type": "stats",
                            "data": {
                                "metrics": [
                                    {"id": "1", "label": "Total Revenue", "value": "$12.4M", "change": "+23%", "isPositive": True, "icon": "dollar"},
                                    {"id": "2", "label": "Active Clients", "value": "67", "change": "+12%", "isPositive": True, "icon": "users"},
                                    {"id": "3", "label": "Closed Deals", "value": "42", "change": "-2%", "isPositive": False, "icon": "trend"},
                                    {"id": "4", "label": "Conversion Rate", "value": "34%", "change": "+8%", "isPositive": True, "icon": "activity"}
                                ],
                                "period": "Last 30 days"
                            }
                        }
                    elif "poll" in user_msg or "📋" in user_msg:
                        widget_data = {
                            "type": "poll",
                            "data": {
                                "question": "What's your preferred showing time?",
                                "options": [
                                    {"id": "1", "text": "Morning (9am-12pm)", "votes": 12},
                                    {"id": "2", "text": "Afternoon (12pm-5pm)", "votes": 28},
                                    {"id": "3", "text": "Evening (5pm-8pm)", "votes": 45},
                                    {"id": "4", "text": "Weekend", "votes": 34}
                                ],
                                "totalVotes": 119
                            }
                        }
                    elif "table" in user_msg or "📑" in user_msg or "listings" in user_msg:
                        widget_data = {
                            "type": "table",
                            "data": {
                                "title": "Active Listings",
                                "columns": ["Property", "Price", "Status", "Days on Market"],
                                "rows": [
                                    ["123 Oak St", "$475,000", "Active", "12"],
                                    ["456 Elm Ave", "$520,000", "Pending", "8"],
                                    ["789 Maple Dr", "$395,000", "Active", "22"],
                                    ["321 Pine Ln", "$680,000", "Active", "5"],
                                    ["654 Cedar Ct", "$425,000", "Pending", "15"]
                                ]
                            }
                        }
                    elif "calendar" in user_msg or "📅" in user_msg:
                        widget_data = {
                            "type": "calendar",
                            "data": {
                                "title": "This Week's Schedule",
                                "events": [
                                    {"date": "2025-12-30", "time": "2:00 PM", "title": "Open House - 123 Oak St", "type": "showing"},
                                    {"date": "2025-12-31", "time": "10:00 AM", "title": "Closing - 456 Elm Ave", "type": "closing"},
                                    {"date": "2026-01-02", "time": "3:00 PM", "title": "Property Showing", "type": "showing"},
                                    {"date": "2026-01-03", "time": "11:00 AM", "title": "Client Meeting", "type": "meeting"}
                                ]
                            }
                        }
                    elif "select opportunity" in user_msg or "opportunities" in user_msg or "🎯" in user_msg:
                        widget_data = {
                            "type": "opportunity_selection",
                            "data": {}
                        }
                    elif "create opportunity" in user_msg or "new opportunity" in user_msg or "➕" in user_msg:
                        widget_data = {
                            "type": "opportunity_flow",
                            "data": {}
                        }
                    elif "78642" in user_msg or ("propert" in user_msg and ("78642" in user_msg or "in" in user_msg or "at" in user_msg)):
                        print(f"[TRIGGER] Property discovery triggered for: {user_msg}")
                        widget_data = {
                            "type": "property_discovery",
                            "data": {
                                "zipCode": "78642",
                                "count": 5
                            }
                        }
                        response_text = "🏡 I found 5 properties in the 78642 area (Leander, TX). Browse through the carousel below to view details, add properties to your watch list, or link them to opportunities."
                    elif "help" in user_msg or "widgets" in user_msg or "commands" in user_msg:
                        widget_data = {
                            "type": "help",
                            "data": {}
                        }
                    elif "home" in user_msg and "dashboard" in user_msg:
                        widget_data = {
                            "type": "home",
                            "data": {"showDashboard": True}
                        }
                    
                    # Send widget state if we have one
                    if widget_data:
                        print(f"[DEBUG] Sending widget: {widget_data}")
                        yield f'event: state_snapshot\ndata: {json.dumps({"state": {"widget": widget_data}})}\n\n'
                    else:
                        print(f"[DEBUG] No widget triggered for: '{user_msg}'")
                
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
