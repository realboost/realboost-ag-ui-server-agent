# AG-UI Protocol Integration

This document describes the AG-UI (Agent User Interaction) protocol integration in the EY AI ART Agent Orchestrator.

## Overview

The orchestrator exposes an Agent User Interaction compliant endpoint (`/agent`) that provides a streaming chat interface compatible with frontend libraries like CopilotKit and other AG-UI clients. This enables building rich, interactive user interfaces for the orchestrator.

## What is AG-UI?

AG-UI is an open, lightweight, event-based protocol designed to standardize interactions between AI agents and users. Key features include:

- **Real-time Streaming**: Uses Server-Sent Events (SSE) for immediate feedback
- **Standardized Communication**: Consistent message format for reliable interactions
- **Thread Management**: Maintains conversation context across multiple requests
- **Frontend Integration**: Compatible with popular UI libraries like CopilotKit

## Architecture

```
┌─────────────────────┐
│   Web Client        │
│   (Browser/Mobile)  │
│   CopilotKit, etc.  │
└──────────┬──────────┘
           │ HTTP POST + SSE
           ▼
┌─────────────────────┐
│  FastAPI Endpoint   │
│  POST /agent        │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  AG-UI Wrapper      │
│  Event Bridge       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Orchestrator       │
│  Workflow Execution │
└─────────────────────┘
```

## Endpoint Specification

### Request

**URL**: `POST /agent`

**Headers**:
```
Content-Type: application/json
Accept: text/event-stream
```

**Body** (JSON):
```json
{
  "messages": [
    {
      "role": "user",
      "content": "Your message here"
    }
  ],
  "threadId": "optional-conversation-id"
}
```

### Response

**Content-Type**: `text/event-stream`

**Events** (Server-Sent Events format):
```
event: run_started
data: {"threadId":"conversation-123"}

event: text_message_content
data: {"delta":"Response chunk 1"}

event: text_message_content
data: {"delta":"Response chunk 2"}

event: run_finished
data: {"threadId":"conversation-123"}
```

## Usage Examples

### With curl

```bash
curl -X POST http://localhost:5020/agent \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello, what can you help me with?"}
    ],
    "threadId": "conversation-123"
  }'
```

### With Python Test Client

The repository includes a test client script:

```bash
# Basic test
python scripts/test_agui_client.py

# Custom message
python scripts/test_agui_client.py --message "Analyze this data for me"

# With thread ID for conversation context
python scripts/test_agui_client.py --thread-id "conversation-123"

# Custom server URL
python scripts/test_agui_client.py --url "http://localhost:8080/agent"
```

### With JavaScript/TypeScript

```javascript
const response = await fetch('http://localhost:5020/agent', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'text/event-stream'
  },
  body: JSON.stringify({
    messages: [
      { role: 'user', content: 'Hello!' }
    ],
    threadId: 'conversation-123'
  })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  console.log('Received:', chunk);
}
```
## Features

The AG-UI integration supports:

1. **Basic Streaming Chat**: Real-time text message streaming
2. **Thread Management**: Conversation context preservation
3. **Error Handling**: Graceful error responses with details
4. **CORS Support**: Configured for development and production

### Planned Features

Future enhancements will include:

- **Backend Tool Rendering**: Execute tools and stream results
- **Human-in-the-Loop**: Approval workflows for sensitive operations
- **State Synchronization**: Bidirectional state management
- **Custom Events**: Domain-specific event types
- **Workflow Progress**: Real-time workflow execution updates

## Implementation Details

### Files

- **`server/agui_endpoint.py`**: Main Agent endpoint implementation
- **`scripts/test_agui_client.py`**: Test client for development
- **`server/a2a_server.py`**: Server integration (mounts Agent endpoint)

### Key Classes

#### OrchestratorAGUIWrapper

Adapts the orchestrator to the AG-UI protocol:

```python
class OrchestratorAGUIWrapper:
    """
    Wrapper to adapt the orchestrator to AG-UI protocol
    """
    
    async def stream_response(
        self, 
        messages: list, 
        thread_id: str = None
    ) -> AsyncIterator[str]:
        """Stream orchestrator responses in AG-UI format"""
        # Extract user message
        # Execute orchestrator workflow
        # Convert events to AG-UI protocol
        # Yield streaming responses
```

### Adding the Endpoint

The endpoint is automatically mounted when the server starts:

```python
from server.agui_endpoint import add_agent_endpoint

# Add to FastAPI app
add_agent_endpoint(app)

# Endpoint is now available at POST /agent
```

## Configuration

No special configuration is required. The AG-UI endpoint uses the same configuration as the rest of the orchestrator:

- **LLM Configuration**: Uses Azure OpenAI settings from `.env`
- **Port**: Same as main server (default: 5020)
- **CORS**: Configured to allow all origins in development

## Health Check

The `/health` endpoint includes Agent endpoint status:

```bash
curl http://localhost:5020/health | jq .endpoints.agent
```

Response:
```json
{
  "available": true,
  "path": "/agent",
  "protocol": "Agent User Interaction Protocol"
}
```

## Troubleshooting

### AG-UI endpoint not available

**Symptom**: `AG-UI integration not available` warning in logs

**Solution**: The endpoint will fall back to a basic implementation. For full AG-UI protocol support, ensure all dependencies are installed:

```bash
pip install agent-framework-ag-ui
```

### Connection refused

**Symptom**: Client can't connect to `/agui`

**Solution**: Ensure the server is running:

```bash
make run
# Visit http://localhost:5020/ to check status
```

### No streaming response

**Symptom**: Request hangs or returns empty response

**Solution**: 
1. Check that you're using `Accept: text/event-stream` header
2. Verify messages array is not empty
3. Check server logs for errors

### CORS errors

**Symptom**: Browser blocks requests due to CORS policy

**Solution**: For production, configure allowed origins in `.env`:

```bash
SECURITY_ALLOWED_HOSTS=["https://your-frontend.com"]
```

## Resources

### AG-UI Protocol
- [Official AG-UI Documentation](https://docs.ag-ui.com/)
- [AG-UI Protocol Specification](https://docs.ag-ui.com/introduction)
- [AG-UI GitHub Repository](https://github.com/ag-ui-protocol)

### Microsoft Agent Framework
- [AG-UI Integration Guide](https://learn.microsoft.com/en-us/agent-framework/integrations/ag-ui/)
- [Getting Started Tutorial](https://learn.microsoft.com/en-us/agent-framework/integrations/ag-ui/getting-started)
- [Agent Framework Documentation](https://learn.microsoft.com/en-us/agent-framework/)

### CopilotKit
- [CopilotKit Documentation](https://docs.copilotkit.ai/)
- [Microsoft Agent Framework Integration](https://docs.copilotkit.ai/microsoft-agent-framework)
- [AG-UI Dojo Examples](https://dojo.ag-ui.com/microsoft-agent-framework-dotnet)

## Contributing

To extend the AG-UI integration:

1. **Add New Event Types**: Extend `OrchestratorAGUIWrapper.stream_response()`
2. **Implement Tool Rendering**: Add tool execution to the event stream
3. **Add State Management**: Implement state synchronization logic
4. **Enhance Error Handling**: Add detailed error events

See `server/agui_endpoint.py` for TODOs and extension points.

## License

Copyright © 2025 EY. All rights reserved.
