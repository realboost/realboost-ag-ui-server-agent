"""
Agent User Interaction Protocol endpoint implementation
Provides streaming chat interface compatible with AG-UI clients like CopilotKit
Integrates with A2A protocol for agent execution
Supports STATE_SNAPSHOT events for interactive widget rendering
"""

import logging
import uuid
import json
import asyncio
from typing import AsyncIterator
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from starlette.requests import Request
from starlette.responses import StreamingResponse as StarletteStreamingResponse
from starlette.responses import Response

try:
    from agent_framework_ag_ui import (
        add_agent_framework_fastapi_endpoint,
        AgentFrameworkAgent,
    )
    from agent_framework import ChatAgent
    from agent_framework.chat import ChatResponse
    AGUI_AVAILABLE = True
except ImportError:
    AGUI_AVAILABLE = False
    logging.warning("AG-UI integration not available. Install 'agent-framework-ag-ui' package.")

from .config import get_config
from .agui import (
    WidgetIntentDetector,
    WidgetDataGenerator,
    get_widget_response_text,
)
from .agui.response_analyzer import StreamingResponseAnalyzer

logger = logging.getLogger(__name__)


# =============================================================================
# AG-UI Orchestrator Wrapper
# =============================================================================


class OrchestratorAGUIWrapper:
    """
    Wrapper to adapt the orchestrator to AG-UI protocol
    This provides a bridge between our orchestrator and the AG-UI streaming interface
    """

    def __init__(self):
        self.config = get_config()
        self._client = None
        logger.info("🎨 AG-UI Orchestrator Wrapper initialized")

    def _get_openai_client(self):
        """Get or create Azure OpenAI client"""
        if self._client is None:
            try:
                from openai import AzureOpenAI
                self._client = AzureOpenAI(
                    azure_endpoint=self.config.llm_endpoint,
                    api_key=self.config.llm_key,
                    api_version=self.config.llm_version or "2024-10-21,"
                )
                logger.info("✅ Azure OpenAI client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Azure OpenAI client: {e}")
                raise
        return self._client

    async def stream_response(self, messages: list, thread_id: str = None) -> AsyncIterator[str]:
        """
        Stream orchestrator responses using Azure OpenAI directly

        Args:
            messages: List of conversation messages
            thread_id: Optional conversation thread ID

        Yields:
            Text chunks for streaming
        """
        try:
            # Extract the latest user message
            user_message = None
            for msg in reversed(messages):
                if msg.get("role") == "user":
                    user_message = msg.get("content", "")
                    break

            if not user_message:
                raise ValueError("No user message found in conversation")

            logger.info(f"🔄 Processing AG-UI request: {user_message[:100]}...")

            # Check if LLM is configured
            if not self.config.llm_endpoint or not self.config.llm_key:
                error_msg = (
                    "Azure OpenAI is not configured. Please set LLM_ENDPOINT and LLM_KEY "
                    "environment variables. Check the status page at / for configuration details."
                )
                logger.warning(f"⚠️ {error_msg}")
                yield error_msg
                return

            # Try to use Azure OpenAI for streaming response
            try:
                client = self._get_openai_client()

                # Build messages for OpenAI
                openai_messages = [
                    {
                        "role": "system",
                        "content": (
                            "You are an intelligent AI assistant powered by the EY AI Agent Orchestrator. "
                            "Provide helpful, accurate, and concise responses. "
                            "You can help with a wide range of tasks including analysis, writing, coding, and general questions."
                        )
                    }
                ]

                # Add conversation history
                for msg in messages:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if role in ["user", "assistant", "system"] and content:
                        openai_messages.append({"role": role, "content": content})

                logger.info(f"🤖 Calling Azure OpenAI with {len(openai_messages)} messages")

                # Create streaming completion
                stream = client.chat.completions.create(
                    model=self.config.llm_deployment_name or "gpt-4o",
                    messages=openai_messages,
                    stream=True,
                    max_tokens=self.config.llm_max_tokens or 4000,
                    temperature=self.config.llm_temperature or 0.7
                )

                # Stream the response chunks
                for chunk in stream:
                    if chunk.choices and len(chunk.choices) > 0:
                        delta = chunk.choices[0].delta
                        if delta and delta.content:
                            yield delta.content
                            await asyncio.sleep(0.001)  # Small delay for smoother streaming

                logger.info("✅ Azure OpenAI streaming completed")

            except ImportError as e:
                logger.error(f"❌ OpenAI package not installed: {e}")
                yield "The OpenAI package is not installed. Please run: pip install openai"

            except Exception as e:
                logger.error(f"❌ Azure OpenAI error: {e}")
                # Provide a helpful fallback message
                yield f"I apologize, but I encountered an error: {str(e)}. Please check the server configuration."

        except Exception as e:
            logger.error(f"❌ Error in AG-UI stream_response: {str(e)}")
            import traceback
            traceback.print_exc()
            raise


def add_agent_endpoint(app: FastAPI) -> None:
    """
    Add Agent protocol endpoint to the FastAPI application
    
    This endpoint allows AG-UI compatible clients (like CopilotKit) to interact
    with the orchestrator through a standardized streaming interface.
    
    Args:
        app: FastAPI application instance
    """
    if not AGUI_AVAILABLE:
        logger.warning("⚠️  Agent endpoint not available - missing dependencies")
        return
    
    config = get_config()
    
    try:
        # Create orchestrator wrapper
        orchestrator_wrapper = OrchestratorAGUIWrapper()
        
        # Option 1: Use the agent-framework-ag-ui integration if available
        # This provides full AG-UI protocol support with proper event streaming
        try:
            from agent_framework import ChatAgent
            from azure.ai.openai import OpenAIClient
            
            # Create a chat agent using Azure OpenAI
            # This will be wrapped by the AG-UI adapter
            chat_agent = ChatAgent(
                name="orchestrator-agent",
                description="EY AI ART Agent Orchestrator with workflow management",
                client_config={
                    "endpoint": config.llm_endpoint,
                    "api_key": config.llm_key,
                    "deployment": config.llm_deployment_name,
                    "api_version": config.llm_version,
                }
            )
            
            # Add the Agent endpoint using the official integration
            add_agent_framework_fastapi_endpoint(
                app=app,
                agent=chat_agent,
                path="/agent",
                name="orchestrator_agent"
            )
            
            logger.info("✅ Agent endpoint added at /agent (using agent-framework integration)")
            
        except Exception as e:
            logger.warning(f"⚠️  Could not use full Agent integration: {e}")
            logger.info("📝 Falling back to basic Agent endpoint")
            
            # Option 2: Create a basic Agent compatible endpoint manually
            # This is a fallback that provides basic streaming support
            
            @app.post("/agent")
            async def agent_endpoint(request: Request):
                """
                Basic Agent protocol endpoint
                
                Accepts Agent protocol messages and returns streaming responses
                Compatible with CopilotKit and other AG-UI clients
                """
                try:
                    # Parse AG-UI request
                    body = await request.json()
                    messages = body.get("messages", [])
                    thread_id = body.get("threadId") or body.get("thread_id") or str(uuid.uuid4())
                    
                    async def event_generator():
                        """Generate Server-Sent Events (SSE) for Agent protocol"""
                        try:
                            # Send run started event
                            yield f'event: run_started\ndata: {{"threadId":"{thread_id}"}}\n\n'
                            
                            # Stream orchestrator response
                            async for chunk in orchestrator_wrapper.stream_response(messages, thread_id):
                                # Send text content event
                                yield f'event: text_message_content\ndata: {{"delta":"{chunk}"}}\n\n'
                            
                            # Send run finished event
                            yield f'event: run_finished\ndata: {{"threadId":"{thread_id}"}}\n\n'
                            
                        except Exception as e:
                            logger.error(f"Error in event generator: {str(e)}")
                            yield f'event: error\ndata: {{"error":"{str(e)}"}}\n\n'
                    
                    return StreamingResponse(
                        event_generator(),
                        media_type="text/event-stream",
                        headers={
                            "Cache-Control": "no-cache",
                            "Connection": "keep-alive",
                            "X-Accel-Buffering": "no"
                        }
                    )
                    
                except Exception as e:
                    logger.error(f"❌ Agent endpoint error: {str(e)}")
                    raise HTTPException(status_code=500, detail=str(e))
            
            logger.info("✅ Basic Agent endpoint added at /agent")
    
    except Exception as e:
        logger.error(f"❌ Failed to add Agent endpoint: {str(e)}")
        raise


def get_agent_info() -> dict:
    """
    Get information about the Agent endpoint
    
    Returns:
        Dictionary with Agent endpoint information
    """
    return {
        "available": AGUI_AVAILABLE,
        "endpoint": "/agent",
        "protocol": "Agent User Interaction Protocol",
        "description": "Streaming chat interface compatible with CopilotKit and other AG-UI clients",
        "features": [
            "Real-time streaming via Server-Sent Events (SSE)",
            "Standardized message format",
            "Thread management for conversation context",
            "Compatible with AG-UI frontend libraries"
        ],
        "usage": {
            "method": "POST",
            "path": "/agent",
            "content_type": "application/json",
            "body": {
                "messages": [
                    {"role": "user", "content": "your message here"}
                ],
                "threadId": "optional-thread-id"
            }
        },
        "clients": [
            "CopilotKit (https://copilotkit.ai)",
            "AG-UI client libraries",
            "Custom SSE-compatible clients"
        ]
    }


async def agui_options_handler(request: Request):
    """
    Handle OPTIONS requests for CORS preflight for Agent endpoint
    
    Returns CORS headers to allow cross-origin requests from AG-UI clients
    """
    return Response(
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Accept, Authorization",
            "Access-Control-Max-Age": "86400"
        }
    )


async def agui_handler(request: Request):
    """
    Starlette-compatible Agent endpoint handler
    
    Handles POST requests with Agent protocol messages and returns streaming responses
    Compatible with CopilotKit and other AG-UI clients
    Integrates with A2A protocol for agent execution
    """
    try:
        # Parse request body
        body = await request.json()
        messages = body.get("messages", [])
        thread_id = body.get("threadId") or body.get("thread_id") or str(uuid.uuid4())
        run_id = body.get("runId") or body.get("run_id") or str(uuid.uuid4())
        
        # Validate messages
        if not messages:
            return StarletteStreamingResponse(
                content=json.dumps({"error": "No messages provided"}),
                media_type="application/json",
                status_code=400
            )
        
        logger.info(f"🎨 AG-UI request: thread_id={thread_id}, messages={len(messages)}")
        
        # Create orchestrator wrapper
        wrapper = OrchestratorAGUIWrapper()
        
        # Extract user message for intent detection
        user_message = None
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_message = msg.get("content", "")
                break

        # Detect widget intent
        widget_intent = WidgetIntentDetector.detect(user_message) if user_message else None
        widget_data = WidgetDataGenerator.generate(widget_intent) if widget_intent else None

        if widget_intent:
            logger.info(f"🎯 Widget intent detected: {widget_intent.get('type')} (variant: {widget_intent.get('variant')})")

        async def event_generator():
            """Generate Server-Sent Events (SSE) for AG-UI protocol"""
            try:
                # Send run started event
                yield f'event: run_started\ndata: {json.dumps({"threadId": thread_id, "runId": run_id})}\n\n'

                # Generate a message ID for the assistant's response
                message_id = str(uuid.uuid4())

                # Send text message start event
                yield f'event: text_message_start\ndata: {json.dumps({"messageId": message_id, "role": "assistant"})}\n\n'

                # If widget intent detected, use predefined response + STATE_SNAPSHOT
                if widget_data:
                    # Stream the widget-specific response text
                    response_text = get_widget_response_text(widget_intent)
                    for char in response_text:
                        yield f'event: text_message_content\ndata: {json.dumps({"messageId": message_id, "delta": char})}\n\n'
                        await asyncio.sleep(0.01)  # Simulate streaming

                    # Send text message end event
                    yield f'event: text_message_end\ndata: {json.dumps({"messageId": message_id})}\n\n'

                    # Send STATE_SNAPSHOT with widget data
                    state_snapshot = {
                        "state": {
                            "widget": widget_data
                        }
                    }
                    logger.info(f"📊 Emitting STATE_SNAPSHOT for {widget_data.get('type')} widget")
                    yield f'event: state_snapshot\ndata: {json.dumps(state_snapshot)}\n\n'

                else:
                    # No widget intent - use LLM for response with streaming analysis
                    # Create streaming analyzer to detect widget opportunities in LLM response
                    streaming_analyzer = StreamingResponseAnalyzer(
                        original_query=user_message,
                        analysis_interval=100  # Analyze every 100 characters
                    )
                    detected_streaming_widget = None

                    async for chunk in wrapper.stream_response(messages, thread_id):
                        # Send text content event
                        yield f'event: text_message_content\ndata: {json.dumps({"messageId": message_id, "delta": chunk})}\n\n'

                        # Analyze chunk for widget opportunities (if not already detected)
                        if not detected_streaming_widget:
                            detected_streaming_widget = streaming_analyzer.add_chunk(chunk)
                            if detected_streaming_widget:
                                logger.info(f"🔍 Widget detected during LLM streaming: {detected_streaming_widget.get('type')}")

                    # Send text message end event
                    yield f'event: text_message_end\ndata: {json.dumps({"messageId": message_id})}\n\n'

                    # Final analysis if no widget was detected during streaming
                    if not detected_streaming_widget:
                        detected_streaming_widget = streaming_analyzer.finalize()
                        if detected_streaming_widget:
                            logger.info(f"🔍 Widget detected in final analysis: {detected_streaming_widget.get('type')}")

                    # If a widget was detected during LLM streaming, emit STATE_SNAPSHOT
                    if detected_streaming_widget:
                        state_snapshot = {
                            "state": {
                                "widget": detected_streaming_widget
                            }
                        }
                        logger.info(f"📊 Emitting STATE_SNAPSHOT for {detected_streaming_widget.get('type')} widget (from LLM response)")
                        yield f'event: state_snapshot\ndata: {json.dumps(state_snapshot)}\n\n'

                # Send run finished event
                yield f'event: run_finished\ndata: {json.dumps({"threadId": thread_id, "runId": run_id})}\n\n'

            except Exception as e:
                logger.error(f"Error in AG-UI event generator: {str(e)}")
                yield f'event: error\ndata: {json.dumps({"error": str(e)})}\n\n'
        
        return StarletteStreamingResponse(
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
        return StarletteStreamingResponse(
            content=json.dumps({"error": "Invalid JSON", "details": str(e)}),
            media_type="application/json",
            status_code=400
        )
    except Exception as e:
        logger.error(f"❌ AG-UI endpoint error: {str(e)}")
        return StarletteStreamingResponse(
            content=json.dumps({"error": str(e)}),
            media_type="application/json",
            status_code=500
        )
