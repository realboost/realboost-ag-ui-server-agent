"""
A2A FastAPI server implementation using the official A2A SDK
Provides A2A Protocol v0.3.0 compliant endpoints with proper SDK integration
Enhanced with health check and status endpoints
"""

import uvicorn
import logging
import os
import socket
from datetime import datetime, timezone
from typing import Dict, Any
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import HTMLResponse as StarletteHTMLResponse
from starlette.responses import JSONResponse as StarletteJSONResponse
from starlette.responses import FileResponse as StarletteFileResponse
from starlette.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html

from a2a.server.apps import A2ARESTFastAPIApplication
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore

from .card_factory import CardFactory
from .a2a_agent_executor import OrchestratorAgentExecutor
from .config import get_config, validate_configuration
from .agui_simple import add_agui_endpoint, get_agui_info
from .orchestrator_service import get_orchestrator_service
from .orchestrator_routes import orchestrator_routes
from .auth_middleware import AuthMiddleware

logger = logging.getLogger(__name__)


def get_ip_address() -> str:
    """
    Get the local IP address of the agent server.
    Returns the IP address or 'unknown' if unable to determine.
    """
    try:
        # Create a socket to determine the local IP
        # This doesn't actually connect, but determines the best route
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        try:
            # Connect to a public DNS server (doesn't actually send data)
            s.connect(('8.8.8.8', 80))
            ip_address = s.getsockname()[0]
        finally:
            s.close()
        return ip_address
    except Exception as e:
        logger.warning(f"Could not determine IP address: {e}")
        return "unknown"


def get_health_status() -> Dict[str, Any]:
    """
    Generate health status for all subsystems.
    Returns a dict with overall status and subsystem statuses.
    """
    config = get_config()
    validation = validate_configuration(config)
    
    # Check Azure OpenAI status
    azure_openai_status = "UP" if (
        validation['azure_openai']['endpoint_configured'] and 
        validation['azure_openai']['api_key_configured']
    ) else "DEGRADED"
    
    # Check Embedding Service status
    embedding_status = "UP" if (
        validation['embedding']['base_url_configured'] and 
        validation['embedding']['api_key_configured']
    ) else "DEGRADED"
    
    # Check Database status
    database_status = "UP" if validation['database']['password_configured'] else "DEGRADED"
    
    # Determine overall status - UP only if critical systems are UP
    # Azure OpenAI is considered critical for the RAG agent
    overall_status = "UP" if azure_openai_status == "UP" else "DEGRADED"
    
    return {
        "status": overall_status,
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "version": config.version,
        "environment": config.environment,
        "ip_address": get_ip_address(),
        "subsystems": {
            "azure_openai": {
                "status": azure_openai_status,
                "endpoint_configured": validation['azure_openai']['endpoint_configured'],
                "api_key_configured": validation['azure_openai']['api_key_configured'],
                "deployment": validation['azure_openai']['deployment']
            },
            "embedding_service": {
                "status": embedding_status,
                "base_url_configured": validation['embedding']['base_url_configured'],
                "api_key_configured": validation['embedding']['api_key_configured'],
                "provider": validation['embedding']['provider']
            },
            "database": {
                "status": database_status,
                "host": validation['database']['host'],
                "port": validation['database']['port'],
                "password_configured": validation['database']['password_configured']
            },
            "agent": {
                "status": "UP",
                "id": validation['agent']['id'],
                "name": validation['agent']['name'],
                "timeout": validation['agent']['timeout']
            }
        }
    }


async def health_handler(request):
    """Handle /health endpoint with JSON status response"""
    health_status = get_health_status()
    
    # Add AG-UI endpoint information
    agui_info = get_agui_info()
    health_status["endpoints"] = {
        "a2a": {
            "message_send": "/v1/message:send",
            "tasks": "/v1/tasks/{task_id}",
            "agent_card": "/.well-known/agent-card.json"
        },
        "agui": {
            "available": agui_info["available"],
            "path": agui_info["endpoint"],
            "protocol": agui_info["protocol"]
        },
        "orchestrator": {
            "agents": "/api/orchestrator/agents",
            "health": "/api/orchestrator/health"
        },
        "utility": {
            "health": "/health",
            "api_docs": "/api",
            "status": "/"
        }
    }
    
    return StarletteJSONResponse(content=health_status)


async def execute_orchestrator_task(task_id: str, message_text: str, task_store, config):
    """Execute orchestrator task asynchronously using OrchestratorService
    
    Args:
        task_id: Unique task identifier
        message_text: The user's message text to process
        task_store: Task storage instance
        config: Application configuration
    """
    import asyncio
    import uuid
    import traceback
    from a2a.types import TaskStatus, TaskState, TextPart, Artifact
    from a2a.server.agent_execution import RequestContext
    from a2a.server.events import EventQueue
    
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"🎬 Executing task {task_id} with message: '{message_text[:100]}...'")
        
        # Get orchestrator service
        orchestrator = get_orchestrator_service()
        
        # Execute workflow through orchestrator
        logger.info("🤖 Using OrchestratorService for workflow execution")
        result = await orchestrator.execute_workflow(
            input_message=message_text,
            streaming=False
        )
        
        # Extract result text
        if hasattr(result, 'result'):
            result_text = result.result
        elif hasattr(result, '__iter__') and not isinstance(result, str):
            # Handle list of messages
            result_text = "\n\n".join(
                msg.text if hasattr(msg, 'text') else str(msg)
                for msg in result
            )
        else:
            result_text = str(result)
        
        # Update task with result
        task = await task_store.get(task_id)
        task.status = TaskStatus(state="completed")
        
        # Store result as artifact
        artifact = Artifact(
            artifact_id=str(uuid.uuid4()),
            name="response",
            description="Orchestrator response",
            parts=[TextPart(text=result_text)]
        )
        task.artifacts = [artifact]
        
        # Also store in metadata for easy access
        if not task.metadata:
            task.metadata = {}
        task.metadata["result"] = {"output": {"message": result_text}}
        
        await task_store.save(task)
        
        logger.info(f"✅ Task {task_id} completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Task {task_id} failed: {e}")
        traceback.print_exc()
        
        # Update task with error
        try:
            task = await task_store.get(task_id)
            task.status = TaskStatus(state="failed")
            
            # Store error in metadata
            if not task.metadata:
                task.metadata = {}
            task.metadata["error"] = {
                "message": str(e),
                "traceback": traceback.format_exc()
            }
            
            await task_store.save(task)
        except Exception as update_error:
            logger.error(f"❌ Failed to update task status: {update_error}")


async def invoke_handler(request):
    """Handle /invoke endpoint - A2A protocol task invocation"""
    import json
    import uuid
    import asyncio
    from a2a.types import Message, TextPart, Task, TaskStatus, TaskState
    from a2a.server.agent_execution import RequestContext
    from a2a.server.events import EventQueue
    
    logger = logging.getLogger(__name__)
    config = get_config()
    
    try:
        # Parse request body
        body = await request.body()
        data = json.loads(body)
        
        input_data = data.get('input', {})
        
        # Validate that message is provided
        if not input_data or 'message' not in input_data or not input_data.get('message'):
            return StarletteJSONResponse(
                content={
                    "error": "Validation error",
                    "detail": "Missing required field: input.message"
                },
                status_code=422
            )
        
        message_text = input_data.get('message')
        
        logger.info(f"📬 /invoke called with message: {message_text[:100]}...")
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Get task store from app state (created during app initialization)
        task_store = request.app.state.task_store
        
        # Create A2A Message
        message = Message(
            messageId=str(uuid.uuid4()),
            role="user",
            parts=[TextPart(text=message_text)]
        )
        
        # Create task (A2A SDK format)
        context_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            context_id=context_id,
            status=TaskStatus(state="working")
        )
        
        # Store task
        await task_store.save(task)
        logger.info(f"✅ Created task: {task_id}")
        
        # Execute asynchronously (pass message_text directly)
        asyncio.create_task(execute_orchestrator_task(task_id, message_text, task_store, config))
        
        # Build task URL using request host or config
        host_header = request.headers.get("host", f"localhost:{config.port}")
        scheme = request.url.scheme or "http"
        task_url = f"{scheme}://{host_header}/tasks/{task_id}"
        
        response = {
            "task_id": task_id,
            "task_url": task_url,
            "status": {
                "state": "running"
            }
        }
        
        return StarletteJSONResponse(content=response, status_code=202)
        
    except Exception as e:
        logger.error(f"❌ Error in /invoke: {e}")
        import traceback
        traceback.print_exc()
        return StarletteJSONResponse(
            content={"error": str(e), "details": traceback.format_exc()},
            status_code=500
        )


async def tasks_handler(request):
    """Handle /tasks/{task_id} endpoint - get task status"""
    logger = logging.getLogger(__name__)
    
    try:
        task_id = request.path_params.get("task_id", "unknown")
        logger.info(f"📋 /tasks/{task_id} requested")
        
        # Get task store from app state
        task_store = request.app.state.task_store
        
        # Retrieve task
        task = await task_store.get(task_id)
        
        if not task:
            return StarletteJSONResponse(
                content={"error": f"Task {task_id} not found"},
                status_code=404
            )
        
        # Build response
        response = {
            "id": task_id,  # A2A standard field
            "task_id": task_id,  # Backward compatibility
            "status": {
                "state": task.status.state.value if hasattr(task.status.state, 'value') else str(task.status.state)
            }
        }
        
        # Add result from metadata if available
        if task.metadata:
            if "result" in task.metadata:
                response["result"] = task.metadata["result"]
            elif "error" in task.metadata:
                response["error"] = task.metadata["error"]
        
        # Add artifacts if available
        if task.artifacts:
            artifacts_data = []
            for artifact in task.artifacts:
                artifact_data = {
                    "artifact_id": artifact.artifact_id,
                    "name": artifact.name,
                    "description": artifact.description
                }
                # Extract text from parts
                if artifact.parts:
                    texts = []
                    for part in artifact.parts:
                        if hasattr(part, 'text'):
                            texts.append(part.text)
                    if texts:
                        artifact_data["text"] = "\n".join(texts)
                artifacts_data.append(artifact_data)
            response["artifacts"] = artifacts_data
        
        return StarletteJSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"❌ Error in /tasks: {e}")
        import traceback
        traceback.print_exc()
        return StarletteJSONResponse(
            content={"error": str(e), "details": traceback.format_exc()},
            status_code=500
        )


async def openapi_spec_handler(request):
    """Handle /openapi.json endpoint with OpenAPI specification"""
    config = get_config()
    
    # Dynamically determine the server URL from the request
    # This ensures Swagger UI uses the correct port (e.g., 5020 for local dev)
    host_header = request.headers.get("host", f"localhost:{config.port}")
    scheme = request.url.scheme or "http"
    server_url = f"{scheme}://{host_header}"
    
    openapi_spec = {
        "openapi": "3.1.0",
        "info": {
            "title": config.name,
            "description": f"{config.name} - A2A Protocol v0.3.0 compliant agent orchestrator",
            "version": config.version,
        },
        "servers": [
            {
                "url": server_url,
                "description": "Current server"
            }
        ],
        "paths": {
            "/": {
                "get": {
                    "summary": "Status Page",
                    "description": "HTML status page showing configuration and health",
                    "responses": {
                        "200": {
                            "description": "HTML status page",
                            "content": {
                                "text/html": {
                                    "schema": {
                                        "type": "string"
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/health": {
                "get": {
                    "summary": "Health Check",
                    "description": "Returns health status of all subsystems",
                    "responses": {
                        "200": {
                            "description": "Health status response",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {
                                                "type": "string",
                                                "enum": ["UP", "DEGRADED"]
                                            },
                                            "timestamp": {
                                                "type": "string",
                                                "format": "date-time"
                                            },
                                            "version": {
                                                "type": "string"
                                            },
                                            "environment": {
                                                "type": "string"
                                            },
                                            "subsystems": {
                                                "type": "object"
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/.well-known/agent-card.json": {
                "get": {
                    "summary": "A2A Agent Card",
                    "description": "Returns the A2A Protocol agent card",
                    "responses": {
                        "200": {
                            "description": "A2A agent card",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"},
                                            "description": {"type": "string"},
                                            "version": {"type": "string"},
                                            "url": {"type": "string"},
                                            "skills": {"type": "array"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/v1/message:send": {
                "post": {
                    "summary": "Send Message (A2A Protocol)",
                    "description": "Send a message to the agent according to A2A Protocol v0.3.0. Creates a task and returns task ID for status tracking.",
                    "tags": ["A2A Protocol"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "message": {
                                            "type": "string",
                                            "description": "Message text to send to agent"
                                        },
                                        "context": {
                                            "type": "object",
                                            "description": "Optional context data"
                                        }
                                    },
                                    "required": ["message"]
                                },
                                "example": {
                                    "message": "What is quantum computing?",
                                    "context": {}
                                }
                            }
                        }
                    },
                    "responses": {
                        "202": {
                            "description": "Task created and accepted for processing",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "task_id": {
                                                "type": "string",
                                                "description": "Unique task identifier"
                                            },
                                            "task_url": {
                                                "type": "string",
                                                "description": "URL to check task status"
                                            },
                                            "status": {
                                                "type": "object",
                                                "properties": {
                                                    "state": {
                                                        "type": "string",
                                                        "enum": ["running", "completed", "failed"]
                                                    }
                                                }
                                            }
                                        }
                                    },
                                    "example": {
                                        "task_id": "abc-123-def-456",
                                        "task_url": "http://localhost:5020/v1/tasks/abc-123-def-456",
                                        "status": {"state": "running"}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/v1/tasks/{task_id}": {
                "get": {
                    "summary": "Get Task Status (A2A Protocol)",
                    "description": "Get the status and result of a task created via message:send",
                    "tags": ["A2A Protocol"],
                    "parameters": [
                        {
                            "name": "task_id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "string"
                            },
                            "description": "The task identifier"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Task status",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "task_id": {"type": "string"},
                                            "status": {"type": "string"},
                                            "result": {"type": "object"}
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "Task not found"
                        }
                    }
                }
            },
            "/v1/tasks/{task_id}/cancel": {
                "post": {
                    "summary": "Cancel Task (A2A Protocol)",
                    "description": "Cancel a running task",
                    "tags": ["A2A Protocol"],
                    "parameters": [
                        {
                            "name": "task_id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "string"
                            },
                            "description": "The task identifier"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Task cancelled successfully"
                        },
                        "404": {
                            "description": "Task not found"
                        }
                    }
                }
            },
            "/agui": {
                "post": {
                    "summary": "AG-UI Streaming Chat",
                    "description": "Agent User Interaction (AG-UI) protocol endpoint for real-time streaming chat using Server-Sent Events (SSE). Compatible with CopilotKit and other AG-UI clients. Supports conversation threading and streaming responses.",
                    "tags": ["AG-UI Protocol", "Streaming"],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["messages"],
                                    "properties": {
                                        "messages": {
                                            "type": "array",
                                            "description": "Array of conversation messages",
                                            "items": {
                                                "type": "object",
                                                "required": ["role", "content"],
                                                "properties": {
                                                    "role": {
                                                        "type": "string",
                                                        "enum": ["user", "assistant", "system"],
                                                        "description": "Message role"
                                                    },
                                                    "content": {
                                                        "type": "string",
                                                        "description": "Message content"
                                                    }
                                                }
                                            }
                                        },
                                        "threadId": {
                                            "type": "string",
                                            "description": "Optional conversation thread ID for context"
                                        },
                                        "runId": {
                                            "type": "string",
                                            "description": "Optional run ID for tracking"
                                        }
                                    }
                                },
                                "example": {
                                    "messages": [
                                        {"role": "user", "content": "Hello, what can you help me with?"}
                                    ],
                                    "threadId": "conversation-123"
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Server-Sent Events stream with Agent protocol events",
                            "content": {
                                "text/event-stream": {
                                    "schema": {
                                        "type": "string",
                                        "description": "SSE stream with events: run_started, text_message_start, text_message_content, text_message_end, run_finished"
                                    },
                                    "example": "event: run_started\\ndata: {\"threadId\":\"123\",\"runId\":\"456\"}\\n\\nevent: text_message_content\\ndata: {\"messageId\":\"789\",\"delta\":\"Hello\"}\\n\\n"
                                }
                            }
                        },
                        "400": {
                            "description": "Bad request - invalid input or missing messages"
                        },
                        "500": {
                            "description": "Internal server error"
                        }
                    }
                },
                "options": {
                    "summary": "CORS preflight for AG-UI",
                    "description": "Handles CORS preflight requests for AG-UI endpoint",
                    "responses": {
                        "200": {
                            "description": "CORS headers returned"
                        }
                    }
                }
            }
        }
    }
    
    return StarletteJSONResponse(content=openapi_spec)


async def swagger_handler(request):
    """Handle /api endpoint for Swagger UI documentation"""
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Copilot Server Agent - API Documentation",
        swagger_favicon_url="/static/favicon.svg"
    )


async def homepage_handler(request):
    """Serve the homepage from static files"""
    static_path = Path(__file__).parent / "static"
    index_path = static_path / "index.html"
    
    if index_path.exists():
        return StarletteFileResponse(str(index_path))
    
    # Fallback to status handler if index.html doesn't exist
    return await root_status_handler(request)


async def favicon_handler(request):
    """Serve the favicon"""
    static_path = Path(__file__).parent / "static"
    favicon_path = static_path / "favicon.svg"
    
    if favicon_path.exists():
        return StarletteFileResponse(str(favicon_path), media_type="image/svg+xml")
    
    # Return 404 if favicon doesn't exist
    return StarletteJSONResponse({"error": "Favicon not found"}, status_code=404)


async def root_status_handler(request):
    """Handle root endpoint for environment status"""
    config = get_config()
    validation = validate_configuration(config)
    
    # Generate HTML status page
    html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{config.name} - Status</title>
            <link rel="icon" type="image/svg+xml" href="/static/favicon.svg">
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    max-width: 1200px;
                    margin: 40px auto;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                h1 {{
                    color: #2c3e50;
                    border-bottom: 3px solid #3498db;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #34495e;
                    margin-top: 30px;
                    border-bottom: 2px solid #95a5a6;
                    padding-bottom: 5px;
                }}
                .section {{
                    background: white;
                    padding: 20px;
                    margin: 20px 0;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}
                .status {{
                    display: flex;
                    justify-content: space-between;
                    padding: 10px;
                    margin: 5px 0;
                    border-radius: 4px;
                    background-color: #f8f9fa;
                }}
                .status-key {{
                    font-weight: bold;
                    color: #495057;
                }}
                .status-value {{
                    color: #6c757d;
                }}
                .configured {{
                    color: #28a745;
                    font-weight: bold;
                }}
                .not-configured {{
                    color: #dc3545;
                    font-weight: bold;
                }}
                .warning {{
                    background-color: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
                .success {{
                    background-color: #d4edda;
                    border-left: 4px solid #28a745;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
                .info {{
                    background-color: #d1ecf1;
                    border-left: 4px solid #17a2b8;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
                code {{
                    background-color: #f4f4f4;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-family: 'Courier New', monospace;
                }}
                .env-var {{
                    display: inline-block;
                    margin: 5px;
                    padding: 5px 10px;
                    background-color: #e9ecef;
                    border-radius: 4px;
                    font-family: 'Courier New', monospace;
                    font-size: 0.9em;
                }}
            </style>
        </head>
        <body>
            <h1>🚀 {config.name}</h1>
            <div class="info">
                <strong>Version:</strong> {config.version}<br>
                <strong>Environment:</strong> {config.environment}<br>
                <strong>A2A Protocol:</strong> v0.3.0<br>
                <strong>Status:</strong> Running
            </div>
            
            <div class="section">
                <h2>📋 Configuration Status</h2>
                
                <h3>Azure OpenAI (LLM)</h3>
                <div class="status">
                    <span class="status-key">Endpoint:</span>
                    <span class="status-value {'configured' if validation['azure_openai']['endpoint_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['azure_openai']['endpoint_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">API Key:</span>
                    <span class="status-value {'configured' if validation['azure_openai']['api_key_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['azure_openai']['api_key_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">Deployment:</span>
                    <span class="status-value">{validation['azure_openai']['deployment']}</span>
                </div>
                <div class="status">
                    <span class="status-key">API Version:</span>
                    <span class="status-value">{validation['azure_openai']['api_version']}</span>
                </div>
                
                {'<div class="warning"><strong>⚠️ Warning:</strong> Azure OpenAI is not configured. Local agent functionality will be unavailable. Set <code>LLM_ENDPOINT</code> and <code>LLM_KEY</code> environment variables.</div>' if not validation['azure_openai']['endpoint_configured'] or not validation['azure_openai']['api_key_configured'] else '<div class="success"><strong>✅ Success:</strong> Azure OpenAI is properly configured.</div>'}
                
                <h3>Embedding Service</h3>
                <div class="status">
                    <span class="status-key">Provider:</span>
                    <span class="status-value">{validation['embedding']['provider']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Base URL:</span>
                    <span class="status-value {'configured' if validation['embedding']['base_url_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['embedding']['base_url_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">Model:</span>
                    <span class="status-value">{validation['embedding']['model']}</span>
                </div>
                <div class="status">
                    <span class="status-key">API Key:</span>
                    <span class="status-value {'configured' if validation['embedding']['api_key_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['embedding']['api_key_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                
                <h3>Database</h3>
                <div class="status">
                    <span class="status-key">Host:</span>
                    <span class="status-value">{validation['database']['host']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Port:</span>
                    <span class="status-value">{validation['database']['port']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Username:</span>
                    <span class="status-value">{validation['database']['username']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Password:</span>
                    <span class="status-value {'configured' if validation['database']['password_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['database']['password_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">Platform DB:</span>
                    <span class="status-value">{validation['database']['platform_db']}</span>
                </div>
                
                <h3>Agent Configuration</h3>
                <div class="status">
                    <span class="status-key">Agent ID:</span>
                    <span class="status-value">{validation['agent']['id']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Agent Name:</span>
                    <span class="status-value">{validation['agent']['name']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Description:</span>
                    <span class="status-value">{validation['agent']['description']}</span>
                </div>
                
                <h3>Workflow Configuration</h3>
                <div class="status">
                    <span class="status-key">Nodes:</span>
                    <span class="status-value {'configured' if validation['workflow']['nodes_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['workflow']['nodes_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">Edges:</span>
                    <span class="status-value {'configured' if validation['workflow']['edges_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['workflow']['edges_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                <div class="status">
                    <span class="status-key">Agents:</span>
                    <span class="status-value {'configured' if validation['workflow']['agents_configured'] else 'not-configured'}">
                        {'✅ Configured' if validation['workflow']['agents_configured'] else '❌ Not Configured'}
                    </span>
                </div>
                
                <h3>Orchestrator Settings</h3>
                <div class="status">
                    <span class="status-key">Max Concurrent Workflows:</span>
                    <span class="status-value">{validation['orchestrator']['max_concurrent_workflows']}</span>
                </div>
                <div class="status">
                    <span class="status-key">Default Timeout:</span>
                    <span class="status-value">{validation['orchestrator']['default_timeout']}s</span>
                </div>
                <div class="status">
                    <span class="status-key">Checkpoints:</span>
                    <span class="status-value">{'✅ Enabled' if validation['orchestrator']['checkpoint_enabled'] else '❌ Disabled'}</span>
                </div>
            </div>
            
            <div class="section">
                <h2>🔧 Required Environment Variables</h2>
                <p>To configure missing settings, set these environment variables:</p>
                
                <h3>Azure OpenAI (Required for local agents)</h3>
                <div class="env-var">LLM_ENDPOINT</div>
                <div class="env-var">LLM_KEY</div>
                <div class="env-var">LLM_DEPLOYMENT_NAME</div>
                <div class="env-var">LLM_VERSION</div>
                
                <h3>Embedding Service (Optional)</h3>
                <div class="env-var">EMBED_BASE_URL</div>
                <div class="env-var">EMBED_API_KEY</div>
                <div class="env-var">EMBED_MODEL</div>
                
                <h3>Database (Optional)</h3>
                <div class="env-var">DB_HOST or PG_HOST</div>
                <div class="env-var">DB_PORT or PG_PORT</div>
                <div class="env-var">DB_USERNAME or PG_USER</div>
                <div class="env-var">DB_PASSWORD or PG_PASSWORD</div>
                
                <h3>Workflow Configuration (Required for orchestration)</h3>
                <div class="env-var">WORKFLOW_NODES</div>
                <div class="env-var">WORKFLOW_EDGES</div>
                <div class="env-var">AGENT_LIST</div>
            </div>
            
            <div class="section">
                <h2>📚 API Endpoints</h2>
                
                <h3>🤖 A2A Protocol (Agent-to-Agent)</h3>
                <ul>
                    <li><strong>GET /.well-known/agent-card.json</strong> - A2A agent card</li>
                    <li><strong>POST /invoke</strong> - Invoke agent task</li>
                    <li><strong>GET /tasks/{{task_id}}</strong> - Get task status</li>
                    <li><strong>POST /tasks/{{task_id}}/cancel</strong> - Cancel task</li>
                </ul>
                
                <h3>🎨 AG-UI Protocol (Agent User Interaction)</h3>
                <ul>
                    <li><strong>POST /agent</strong> - Streaming chat interface (Server-Sent Events)</li>
                    <li>Compatible with CopilotKit and other AG-UI clients</li>
                    <li>Supports real-time streaming, thread management, and standardized messaging</li>
                </ul>
                
                <h3>📊 Utility Endpoints</h3>
                <ul>
                    <li><strong>GET /</strong> - This status page</li>
                    <li><strong>GET /health</strong> - JSON health check with subsystem status</li>
                    <li><strong>GET /api</strong> - Swagger API documentation</li>
                </ul>
            </div>
            
            <div class="info">
                <strong>📖 Documentation:</strong> For more information, see the <a href="https://github.com/ey-org/ey-ai-art-agent-orchestrator">project README</a>.<br>
                <strong>🕒 Server Time:</strong> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}<br>
                <strong>🔗 API Documentation:</strong> <a href="/api">Swagger UI</a><br>
                <strong>🤖 A2A Agent Card:</strong> <a href="/.well-known/agent-card.json" target="_blank">View Agent Card</a>
            </div>
        </body>
        </html>
        """
    return StarletteHTMLResponse(content=html_content)


def create_a2a_fastapi_app() -> Starlette:
    """
    Create A2A Protocol v0.3.0 compliant FastAPI application using official SDK
    Enhanced with health check and status endpoints
    """
    config = get_config()
    
    # Initialize card factory and get agent card (already in A2A SDK format)
    card_factory = CardFactory()
    agent_card = card_factory.create_default_agent_card()
    
    # Create shared task store
    task_store = InMemoryTaskStore()
    
    # Create request handler with our orchestrator executor
    request_handler = DefaultRequestHandler(
        agent_executor=OrchestratorAgentExecutor(),
        task_store=task_store,
    )
    
    # Create A2A REST Starlette application
    a2a_app = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler
    )
    
    # Build the Starlette app from A2A application
    app = a2a_app.build()
    
    # Store task_store in app state for access in route handlers
    app.state.task_store = task_store
    
    # Add CORS middleware to allow Swagger UI and other clients to access the API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins for local development
        allow_credentials=True,
        allow_methods=["*"],  # Allow all methods
        allow_headers=["*"],  # Allow all headers
    )
    
    # Add Auth0 Middleware
    # Ensure this comes AFTER CORS middleware so OPTIONS requests are handled correctly
    if config.auth0_domain and config.auth0_api_audience:
        app.add_middleware(
            AuthMiddleware,
            domain=config.auth0_domain,
            audience=config.auth0_api_audience
        )
        logger.info(f"🔒 Auth0 Middleware enabled for domain: {config.auth0_domain}")
    else:
        logger.warning("⚠️  Auth0 Middleware NOT enabled - missing config")
    
    # Mount static files directory
    static_path = Path(__file__).parent / "static"
    if static_path.exists():
        from starlette.staticfiles import StaticFiles
        app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    
    # Add custom endpoints - insert A2A endpoints first, then append other routes
    # A2A Protocol endpoints (must be first to avoid being masked)
    invoke_route = Route("/invoke", invoke_handler, methods=["POST"])
    tasks_route = Route("/tasks/{task_id}", tasks_handler, methods=["GET"])
    app.routes.insert(0, invoke_route)
    app.routes.insert(1, tasks_route)
    
    # Widget profile endpoints
    async def widgets_profile_handler(request):
        """Get complete widget profile"""
        from .widget_profile import get_widget_profile
        return StarletteJSONResponse(content=get_widget_profile())
    
    async def widget_detail_handler(request):
        """Get specific widget by ID"""
        from .widget_profile import get_widget_by_id
        widget_id = request.path_params.get("widget_id")
        widget = get_widget_by_id(widget_id)
        if not widget:
            return StarletteJSONResponse(content={"error": "Widget not found"}, status_code=404)
        return StarletteJSONResponse(content=widget)
    
    # Custom utility endpoints
    openapi_route = Route("/openapi.json", openapi_spec_handler, methods=["GET"])
    swagger_route = Route("/api", swagger_handler, methods=["GET"])
    health_route = Route("/health", health_handler, methods=["GET"])
    homepage_route = Route("/", homepage_handler, methods=["GET"])
    status_route = Route("/status", root_status_handler, methods=["GET"])
    favicon_route = Route("/favicon.ico", favicon_handler, methods=["GET"])
    favicon_svg_route = Route("/favicon.svg", favicon_handler, methods=["GET"])
    widgets_profile_route = Route("/api/widgets/profile", widgets_profile_handler, methods=["GET"])
    widget_detail_route = Route("/api/widgets/{widget_id}", widget_detail_handler, methods=["GET"])
    
    # Add AG-UI endpoint directly as a Starlette route (POST and OPTIONS for CORS)
    try:
        from .agui_simple import agui_handler, agui_options_handler
        agui_post_route = Route("/agui", agui_handler, methods=["POST"])
        agui_options_route = Route("/agui", agui_options_handler, methods=["OPTIONS"])
        app.routes.insert(2, agui_post_route)  # Insert after A2A routes
        app.routes.insert(3, agui_options_route)  # Add OPTIONS support
        logger.info("✅ AG-UI endpoint added at /agui (POST + OPTIONS)")
    except Exception as e:
        logger.warning(f"⚠️  Could not add AG-UI endpoint: {e}")
    
    # Add orchestrator routes
    for route in orchestrator_routes:
        app.routes.append(route)
    
    # Append non-conflicting routes
    app.routes.append(widgets_profile_route)
    app.routes.append(widget_detail_route)
    app.routes.append(openapi_route)
    app.routes.append(swagger_route)
    app.routes.append(health_route)
    app.routes.append(status_route)
    app.routes.append(favicon_route)
    app.routes.append(favicon_svg_route)
    # Homepage route "/" should be last to act as catch-all
    app.routes.append(homepage_route)
    
    logger.info(f"🎨 Widget profile endpoint registered at /api/widgets/profile")
    
    # Add startup event logging
    @app.on_event("startup")
    async def startup_event():
        logger.info(f"🚀 {config.name} v{config.version} starting up...")
        logger.info(f"📡 Environment: {config.environment}")
        logger.info(f"🤖 A2A Agent ID: {config.agent_id}")
        logger.info(f"⚡ A2A Protocol: v0.3.0")
        
        # Initialize orchestrator service
        try:
            orchestrator = get_orchestrator_service()
            await orchestrator.initialize()
            logger.info("✅ Orchestrator Service initialized")
            if config.gateway_enabled:
                logger.info(f"🌉 AgentGateway: {config.gateway_url}")
        except Exception as e:
            logger.warning(f"⚠️ Orchestrator initialization failed: {e}")
            logger.warning("Continuing without orchestrator")
        
        logger.info(f"🌐 A2A Endpoints: POST /v1/message:send, GET /v1/tasks/{{task_id}}")
        logger.info(f"🎨 AG-UI Endpoint: POST /agui (streaming chat)")
        logger.info(f"🔧 Orchestrator: GET /api/orchestrator/agents, /api/orchestrator/health")
        logger.info(f"📊 Utility Endpoints: / (status), /api (docs), /health")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        logger.info("👋 Application shutting down...")
        
        # Cleanup orchestrator service
        try:
            orchestrator = get_orchestrator_service()
            await orchestrator.shutdown()
            logger.info("✅ Orchestrator Service shutdown complete")
        except Exception as e:
            logger.warning(f"⚠️ Orchestrator shutdown error: {e}")
    
    return app


def run_a2a_server(host: str = "0.0.0.0", port: int = 8080, debug: bool = False):
    """
    Run the A2A FastAPI server
    """
    app = create_a2a_fastapi_app()
    
    uvicorn.run(
        app, 
        host=host, 
        port=port,
        log_level="debug" if debug else "info",
        reload=False,  # Disable reload to avoid import string requirement
        access_log=True,
        use_colors=True
    )