# EY.ai AG-UI Server Agent - Microsoft Agent Framework

## Overview

This repository contains the **EY.ai AG-UI Server Agent**, an **integrated A2A-compliant agent** with **AG-UI streaming server** built on Microsoft Agent Framework. It combines multi-agent workflow orchestration capabilities with real-time streaming chat interfaces for rich interactive agent experiences.

### Key Capabilities

1. **A2A Protocol (Agent-to-Agent Communication)**
   - Standards-compliant A2A Protocol v0.3.0 implementation
   - Long-running task support with task status tracking via `/invoke` and `/tasks/{id}` endpoints
   - Agent discovery via `.well-known/agent-card.json`
   - Multi-agent workflow orchestration using Microsoft Agent Framework

2. **AG-UI Protocol (Interactive Streaming Chat)**
   - Real-time streaming via Server-Sent Events (SSE) at `/agui` endpoint
   - Compatible with AG-UI clients like CopilotKit and custom web applications
   - Supports conversation threading and context management
   - Interactive widget rendering with STATE_SNAPSHOT events

3. **Dynamic Workflow Orchestration**
   - Define workflows in YAML/JSON with graph-based architecture
   - Support for sequential, parallel, and conditional routing patterns
   - Nodes represent agents, edges define message flow
   - Built-in error handling and retry logic

The system follows a modular design with clean separation between workflow orchestration, agent management, API handling, and streaming interfaces.

This server is designed to be deployed on the ART Platform for creating Group CR (Custom Resource). **Before you can deploy and test this server in ART, you must first initialize the platform** by following the setup instructions in the [EY AI ART Runtime](https://github.com/ey-org/ey-ai-art-cli?tab=readme-ov-file#-initialize-the-art-runtime) documentation.

For more detailed documentation including workflow definitions, API endpoints, AG-UI integration, and advanced features, please see [DETAILS.md](docs/DETAILS.md) and [AG-UI.md](docs/AG-UI.md).

## Architecture

### Server Technology
The EY.ai AG-UI Server Agent uses **Uvicorn**, a lightning-fast ASGI server, to run the FastAPI application. Uvicorn provides:
- High performance async request handling
- Auto-reload during development (watches for file changes)
- Production-ready performance
- HTTP/1.1 and WebSocket support
- Graceful shutdowns

The server configuration:
- **Local Development**: Port 5020 with auto-reload enabled (`--reload`)
- **Docker Container**: Internal port 8080 (mapped to host port 5020)
- **Host**: 0.0.0.0 (accepts connections from all interfaces)

## Local Development

### Prerequisites

- Python 3.11+
- Docker Desktop (running)
- k3d local cluster
- kubectl v1.20+
- Azure OpenAI access

### Local Setup

1. Clone the repository:

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.dev.txt
   ```

3. **(Optional)** Copy the example environment file and configure it:
   ```bash
   cp .env.example .env
   # Edit .env with your Azure OpenAI configuration
   ```
   
   **Note:** The application will start successfully even without environment variables configured. You can start the server and visit the status page at `http://localhost:5020/` to see which environment variables need to be set for full functionality.

### Setting Up Parameters for Null Platform (Fabric)

When deploying to Null Platform (Fabric), you can automatically sync your local environment variables to the platform using the `make params` command. This eliminates the need to manually configure each parameter in the Fabric dashboard.

#### Prerequisites

1. **Install Null Platform CLI**:
   ```bash
   npm install -g @nullplatform/cli
   ```

2. **Get your API Key**:
   - Go to your App Dashboard at [https://nullplatform.com](https://nullplatform.com)
   - Click the user profile icon
   - Click "Copy personal access token"

3. **Export the API Key**:
   ```bash
   export NP_TOKEN=<your-token>
   ```

4. **Get your App NRN** (Null Resource Name):
   - Go to your Application Dashboard at [https://nullplatform.com](https://nullplatform.com)
   - Click the **NRN button** to copy your application's NRN
   - Format: `organization=ID:account=ID:namespace=ID:application=ID`
   - Add it to your `.env` file:
     ```bash
     # Open .env and add your copied NRN:
     APP_NRN=organization=1234567890:account=9876543210:namespace=1122334455:application=5544332211
     ```

#### Configure Parameters

Once you have the prerequisites set up and configured your `.env` file with actual values (not just the placeholders from `.env.example`), run:

```bash
# Basic usage - reads APP_NRN from .env file
make params
```

Or specify NRN directly (bypasses .env file):

```bash
# Option 1: Using NRN variable (cleanest syntax)
make params NRN=organization=1234567890:account=9876543210:namespace=1122334455:application=5544332211

# Option 2: Using ARGS variable
make params ARGS="--nrn organization=1234567890:account=9876543210:namespace=1122334455:application=5544332211"

# Option 3: Call script directly
./scripts/configure-parameters.sh --nrn organization=1234567890:account=9876543210:namespace=1122334455:application=5544332211
```

**Note**: Replace the example organization/account/namespace/application IDs with your actual NRN copied from the Application Dashboard.

#### What This Does

The `make params` command will:

1. Check if Null Platform CLI is installed
2. Verify `NP_TOKEN` is set
3. Check if `.env` file exists (creates from `.env.example` if needed)
4. Determine the App NRN (from `.env` or command line)
5. Ask for confirmation before proceeding
6. Read all parameters from `.env` file
7. Create/update parameters in Null Platform
8. Automatically mark sensitive values as secrets (API keys, passwords, etc.)

**Secret Parameters** (automatically marked as secret):
- `LLM_KEY`
- `EMBEDDING_API_KEY`
- `DB_PASSWORD`
- `PG_PASSWORD`
- `SECURITY_SECRET_KEY`
- `NP_TOKEN`

#### Verification

After running `make params`, you can:
1. Verify parameters in the Null Platform dashboard
2. Deploy your application to Fabric
3. Parameters will be automatically injected at runtime

For more details, see the `.env.example` file which contains all available parameters with descriptions.

#### Troubleshooting

**Issue**: Command not working with flags like `-nrn` or `--nrn`
```bash
# Wrong - make doesn't recognize these as script arguments
make params -nrn organization=123:account=456:namespace=789:application=012
make params --nrn organization=123:account=456:namespace=789:application=012

# Correct - use NRN variable (cleanest)
make params NRN=organization=123:account=456:namespace=789:application=012

# Alternative - use ARGS variable with quotes
make params ARGS="--nrn organization=123:account=456:namespace=789:application=012"

# Alternative - call script directly
./scripts/configure-parameters.sh --nrn organization=123:account=456:namespace=789:application=012
```

**Issue**: APP_NRN not found
- Make sure you've added `APP_NRN=<your-nrn>` to your `.env` file, OR
- Use the `ARGS="--nrn <your-nrn>"` option when calling `make params`

**Issue**: NP_TOKEN not found
- Export the key in your terminal: `export NP_TOKEN=<your-token>`
- Get the token from: Application Dashboard → Click user profile icon → Copy personal access token

## Running and Testing

### Quick Start (No Configuration Required)

You can start the server immediately to check its status and see what needs to be configured:

#### Using Make (Recommended)
```bash
make run
```

#### Using Uvicorn Directly
```bash
# With virtual environment
source .venv/bin/activate
uvicorn server.main:app --host 0.0.0.0 --port 5020 --reload

# Or without virtual environment
uvicorn server.main:app --host 0.0.0.0 --port 5020 --reload
```

#### Using Docker
```bash
# Build the image
make build

# Run the container (maps local port 5020 to container port 8080)
make docker-run
```

#### Using Kubernetes (k3d Local Cluster)

**Note**: This requires the `ey-art-cluster` to be running (managed by ART platform).

```bash
# Check if ey-art-cluster is running
make k3d-cluster-create

# Build and deploy to k3d
make k3d-deploy

# Access the service locally
kubectl port-forward -n default svc/ey-art-orchestrator-service 5020:8080

# View logs
make k8s-logs

# Cleanup resources (keeps cluster)
make k3d-delete
```

Then visit `http://localhost:5020/` to see a detailed status page showing:
- Which environment variables are configured
- Which settings still need to be provided
- Available API endpoints
- Configuration requirements

### Full Setup for Orchestration

1. Use the given `sample_workflow.yaml` file to update the agent URLs and other parameters as needed.

    > As of now only Sequential workflow is supported. Future releases will provide support for complex workflow patterns.

2. There is a python file included to test the orchestrator agent functionality `client_test.py`.  
Use the sample `launch.example.json` file to configure your VSCode debugger to run the test file. (Create a copy of the file named 'launch.json' in the .vscode directory. Eg: .vscode/launch.json). 

3. Run the orchestrator using the debugger configuration "Start Orchestrator".
4. Run the client test using the debugger configuration "Run Client Test".

### Configuration Status

The application now includes built-in endpoints for monitoring configuration:

#### HTML Status Page (`/`)
Visit `http://localhost:5020/` for a comprehensive web interface showing:
- Current configuration status for all services (Azure OpenAI, Embedding, Database, etc.)
- Which environment variables are missing
- Available API endpoints
- System information

#### JSON Health Check (`/health`)
Use `http://localhost:5020/health` for programmatic health monitoring:
- Returns JSON with overall status: `"UP"` or `"DEGRADED"`
- Includes detailed status for each subsystem:
  - `azure_openai` - Azure OpenAI service configuration
  - `embedding_service` - Embedding service configuration
  - `database` - Database connection configuration
  - `workflow_config` - Workflow orchestration configuration
- Overall status is `"UP"` when critical systems (Azure OpenAI and Workflow) are configured
- Each subsystem reports its own status and configuration details

Example health response:
```json
{
  "status": "DEGRADED",
  "timestamp": "2025-11-23T16:32:52.835101Z",
  "version": "1.0.0",
  "environment": "development",
  "subsystems": {
    "azure_openai": {
      "status": "DEGRADED",
      "endpoint_configured": false,
      "api_key_configured": false,
      "deployment": "gpt-4o"
    },
    "workflow_config": {
      "status": "DEGRADED",
      "nodes_configured": false,
      "edges_configured": false,
      "agents_configured": false
    }
  }
}
```

This makes it easy to identify what needs to be configured for full functionality and integrate with monitoring systems.

### Advanced Uvicorn Options

For production or specific deployment scenarios, you can customize uvicorn behavior:

#### Production Mode (No Auto-Reload)
```bash
uvicorn server.main:app --host 0.0.0.0 --port 5020
```

#### With Multiple Workers (Production)
```bash
uvicorn server.main:app --host 0.0.0.0 --port 5020 --workers 4
```

#### With Access Logs
```bash
uvicorn server.main:app --host 0.0.0.0 --port 5020 --access-log
```

#### Custom Log Level
```bash
uvicorn server.main:app --host 0.0.0.0 --port 5020 --log-level info
```

#### HTTPS/SSL (Production)
```bash
uvicorn server.main:app --host 0.0.0.0 --port 5020 \
  --ssl-keyfile=/path/to/key.pem \
  --ssl-certfile=/path/to/cert.pem
```

For more uvicorn options, see: https://www.uvicorn.org/settings/

## API Reference

### Overview

The EY.ai AG-UI Server Agent exposes a REST API compliant with the [A2A (Agent-to-Agent) Protocol v0.3.0](https://microsoft.github.io/agent-framework/). This enables seamless integration with other agents, services, and the Microsoft Agent Framework ecosystem.

### Base URL

- **Local Development**: `http://localhost:5020`
- **Docker**: `http://localhost:5020` (maps to container port 8080)

### Core Endpoints

#### 1. Invoke Agent - `POST /invoke`

Invoke the EY.ai AG-UI Server Agent to process a task. Returns immediately with a task ID for async processing.

**Request:**
```bash
curl -X POST http://localhost:5020/invoke \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "message": "What is quantum computing?"
    }
  }'
```

**Response (202 Accepted):**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_url": "http://localhost:5020/tasks/550e8400-e29b-41d4-a716-446655440000",
  "status": {
    "state": "running"
  }
}
```

**Request Parameters:**
- `input.message` (string, required): The user's question or task description
- `context` (object, optional): Additional context data

**Response Fields:**
- `task_id`: Unique identifier for the task
- `task_url`: Direct URL to check task status (clickable in terminals)
- `status.state`: Current task state (`running`)

**Behavior:**
- **With Workflow Configured**: Uses `DynamicOrchestrator` to execute multi-agent workflow
- **Without Workflow**: Falls back to direct Azure OpenAI ChatAgent
- **No LLM Configured**: Returns helpful configuration instructions

---

#### 2. Get Task Status - `GET /tasks/{task_id}`

Retrieve the status and results of a previously invoked task.

**Request:**
```bash
curl http://localhost:5020/tasks/550e8400-e29b-41d4-a716-446655440000
```

**Response (200 OK) - Completed:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": {
    "state": "completed"
  },
  "result": {
    "output": {
      "message": "Quantum computing is a type of computation that harnesses quantum mechanical phenomena..."
    }
  },
  "artifacts": [
    {
      "artifact_id": "artifact-uuid",
      "name": "response",
      "description": "Orchestrator response",
      "text": "Full response text..."
    }
  ]
}
```

**Response (200 OK) - Failed:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": {
    "state": "failed"
  },
  "error": {
    "message": "Error description",
    "traceback": "Full error traceback..."
  }
}
```

**Response (404 Not Found):**
```json
{
  "error": "Task 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**Task States:**
- `working`: Task is currently being processed
- `completed`: Task finished successfully
- `failed`: Task encountered an error

---

#### 3. Health Check - `GET /health`

Check the EY.ai AG-UI Server Agent's health and configuration status.

**Request:**
```bash
curl http://localhost:5020/health
```

**Response (200 OK):**
```json
{
  "status": "UP",
  "timestamp": "2025-11-30T20:00:00.000000Z",
  "version": "1.0.0",
  "environment": "development",
  "subsystems": {
    "azure_openai": {
      "status": "UP",
      "endpoint_configured": true,
      "api_key_configured": true,
      "deployment": "gpt-4o"
    },
    "embedding_service": {
      "status": "DEGRADED",
      "endpoint_configured": false
    },
    "database": {
      "status": "DEGRADED",
      "configured": false
    },
    "workflow_config": {
      "status": "DEGRADED",
      "nodes_configured": false,
      "edges_configured": false,
      "agents_configured": false
    }
  }
}
```

---

#### 4. Agent Card - `GET /.well-known/agent-card.json`

Get the agent's capability card (A2A Protocol standard).

**Request:**
```bash
curl http://localhost:5020/.well-known/agent-card.json
```

**Response (200 OK):**
```json
{
  "name": "AI Agent Orchestrator",
  "description": "Intelligent workflow orchestrator powered by Microsoft Agent Framework",
  "version": "1.0.0",
  "url": "http://localhost:5020",
  "capabilities": {
    "streaming": true
  },
  "skills": [
    {
      "id": "workflow_orchestration",
      "name": "Workflow Orchestration",
      "description": "Orchestrate complex multi-agent workflows"
    }
  ]
}
```

---

#### 5. API Documentation - `GET /api`

Interactive Swagger UI documentation.

**Access:**
Open `http://localhost:5020/api` in your browser to explore and test all endpoints interactively.

---

#### 6. OpenAPI Specification - `GET /openapi.json`

Get the complete OpenAPI 3.0 specification.

**Request:**
```bash
curl http://localhost:5020/openapi.json
```

---

### Usage Examples

#### Example 1: Simple Question

```bash
# Invoke the agent
RESPONSE=$(curl -s -X POST http://localhost:5020/invoke \
  -H "Content-Type: application/json" \
  -d '{"input": {"message": "What is Python?"}}')

# Extract task URL
TASK_URL=$(echo "$RESPONSE" | jq -r '.task_url')

# Wait for processing (or poll)
sleep 5

# Get result
curl "$TASK_URL" | jq '.result.output.message'
```

#### Example 2: Using Python

```python
import requests
import time

# Invoke agent
response = requests.post(
    "http://localhost:5020/invoke",
    json={"input": {"message": "Explain recursion in programming"}}
)
task_data = response.json()
task_url = task_data["task_url"]

print(f"Task URL: {task_url}")

# Poll for completion
while True:
    result = requests.get(task_url).json()
    if result["status"]["state"] in ["completed", "failed"]:
        break
    time.sleep(2)

# Print result
if result["status"]["state"] == "completed":
    print(result["result"]["output"]["message"])
else:
    print(f"Error: {result['error']['message']}")
```

#### Example 3: Using with Agent Framework

```python
from agent_framework.a2a import A2AAgent
from agent_framework import ChatAgent
from agent_framework.azure import AzureOpenAIChatClient

# Connect to orchestrator as an A2A agent
orchestrator = A2AAgent(url="http://localhost:5020")

# Use as a tool in another agent
orchestrator_tool = orchestrator.as_tool(
    name="workflow_orchestrator",
    description="Multi-agent workflow orchestrator"
)

# Create coordinator agent
chat_client = AzureOpenAIChatClient(
    endpoint="https://your-resource.openai.azure.com",
    api_key="your-key",
    deployment_name="gpt-4o"
)

coordinator = ChatAgent(
    chat_client=chat_client,
    tools=[orchestrator_tool]
)

# Use it
result = await coordinator.run("Plan a complex data migration")
```

---

### Configuration Requirements

#### Minimum Configuration (Direct LLM Mode)

For the EY.ai AG-UI Server Agent to respond with Azure OpenAI:

```bash
export LLM_ENDPOINT="https://your-resource.openai.azure.com"
export LLM_KEY="your-api-key"
export LLM_DEPLOYMENT_NAME="gpt-4o"  # Optional, defaults to "gpt-4o"
```

#### Full Configuration (Workflow Mode)

For multi-agent workflow orchestration:

```bash
# Azure OpenAI (required)
export LLM_ENDPOINT="https://your-resource.openai.azure.com"
export LLM_KEY="your-api-key"
export LLM_DEPLOYMENT_NAME="gpt-4o"

# Workflow Definition (required for orchestration)
export WORKFLOW_NODES='[{"id":"node1","type":"agent","data":{...}}]'
export WORKFLOW_EDGES='[{"source":"node1","target":"node2"}]'
export WORKFLOW_AGENT_LIST='["agent1","agent2"]'

# Embedding (optional)
export EMBED_ENDPOINT="https://your-resource.openai.azure.com"
export EMBED_KEY="your-api-key"
export EMBED_MODEL="text-embedding-ada-002"

# Database (optional)
export DB_HOST="localhost"
export DB_PORT="5432"
export DB_USERNAME="user"
export DB_PASSWORD="password"
```

See the [Configuration Status](#configuration-status) section for checking what's configured.

---

### Error Handling

All endpoints return standard HTTP status codes:

- `200 OK`: Successful request
- `202 Accepted`: Task created and processing
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error (includes error details)

Error responses include details:

```json
{
  "error": "Error message",
  "details": "Detailed traceback or explanation"
}
```

---

### Rate Limiting

Currently, no rate limiting is enforced. For production deployments, consider implementing:
- API gateway rate limiting
- Azure API Management policies
- Application-level throttling

---

## AG-UI Protocol (Agent User Interaction)

The server exposes an **AG-UI Protocol compliant endpoint** for streaming chat interactions, enabling rich interactive agent experiences. This integrates seamlessly with the A2A orchestrator to provide both long-running workflow execution and real-time streaming chat.

### AG-UI Streaming Endpoint

**Endpoint:** `POST /agui`

**Features:**
- Real-time streaming using Server-Sent Events (SSE)
- Standardized AG-UI Protocol message format
- Thread management for conversation context
- Compatible with CopilotKit and custom AG-UI clients
- Integration with A2A orchestrator for workflow execution
- STATE_SNAPSHOT events for interactive widget rendering

### Using the AG-UI Endpoint

#### With curl (streaming):
```bash
curl -X POST http://localhost:5020/agui \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello, what can you help me with?"}
    ],
    "threadId": "conversation-123"
  }'
```

**Response Format (Server-Sent Events):**
```
event: run_started
data: {"threadId":"conversation-123","runId":"abc-456"}

event: text_message_start
data: {"messageId":"msg-789","role":"assistant"}

event: text_message_content
data: {"messageId":"msg-789","delta":"Hello! "}

event: text_message_content
data: {"messageId":"msg-789","delta":"I can help you with..."}

event: text_message_end
data: {"messageId":"msg-789"}

event: run_finished
data: {"threadId":"conversation-123","runId":"abc-456"}
```

#### With the test client script:
```bash
# Basic test
python scripts/test_agui_client.py

# Custom message
python scripts/test_agui_client.py --message "Analyze this data for me"

# With thread ID for conversation context
python scripts/test_agui_client.py --thread-id "conversation-123"
```

### Integration: AG-UI + A2A Agent

The AG-UI endpoint integrates with the A2A agent to provide:

1. **Direct LLM Responses** - For simple queries, responses stream directly from Azure OpenAI
2. **Workflow Orchestration** - For complex tasks, the agent executes multi-agent workflows
3. **Long-Running Tasks** - A2A protocol `/invoke` endpoint for asynchronous workflow execution
4. **Real-Time Streaming** - AG-UI protocol `/agui` endpoint for interactive chat experiences

**Example: Using Both Protocols Together**

```python
import requests

# Option 1: Long-running workflow via A2A
response = requests.post("http://localhost:5020/invoke", json={
    "input": {"message": "Analyze the quarterly sales data"}
})
task_url = response.json()["task_url"]

# Poll for completion
status = requests.get(task_url).json()
print(status["result"])

# Option 2: Interactive streaming chat via AG-UI
import sseclient

response = requests.post("http://localhost:5020/agui", json={
    "messages": [
        {"role": "user", "content": "Explain quantum computing"}
    ]
}, stream=True)

client = sseclient.SSEClient(response)
for event in client.events():
    if event.event == "text_message_content":
        print(event.data, end="", flush=True)
```

### Integrating with CopilotKit

The AG-UI endpoint is compatible with [CopilotKit](https://copilotkit.ai/), allowing you to build rich UI experiences:

```typescript
import { CopilotKit } from "@copilotkit/react-core";

<CopilotKit runtimeUrl="http://localhost:5020/agui">
  <YourApp />
</CopilotKit>
```

### Integrating with Custom Web Applications

Build your own AG-UI compatible client using the AG-UI open source project:

```bash
# Clone the AG-UI project (already in the ag-ui folder)
cd /path/to/ag-ui

# Install dependencies
pnpm install

# Build the SDK
pnpm build

# Use in your application
import { createAGUIClient } from '@ag-ui/sdk';

const client = createAGUIClient({
  baseUrl: 'http://localhost:5020',
  endpoint: '/agui'
});

// Stream responses
for await (const event of client.stream({
  messages: [{ role: 'user', content: 'Hello!' }]
})) {
  console.log(event);
}
```

For more details on the AG-UI protocol, see:
- [AG-UI Protocol Documentation](https://docs.ag-ui.com/)
- [Microsoft Agent Framework AG-UI Integration](https://learn.microsoft.com/en-us/agent-framework/integrations/ag-ui/)
- [docs/AG-UI.md](docs/AG-UI.md) for detailed implementation information
- [CopilotKit Documentation](https://docs.copilotkit.ai/)
- [AG-UI Open Source Project](../ag-ui/README.md) for SDK and integration examples

---

## Kubernetes Deployment

The orchestrator can be deployed to Kubernetes clusters, including local k3d development clusters.

### Prerequisites

- Docker Desktop running
- `kubectl` CLI installed
- For k3d: `k3d` CLI installed ([installation guide](https://k3d.io/#installation))

### Quick Start - k3d Local Cluster

Deploy to a local Kubernetes cluster using k3d.

**Prerequisites**: The `ey-art-cluster` must be running (managed by ART platform).

```bash
# Verify ey-art-cluster is running
make k3d-cluster-create

# Build and deploy
make k3d-deploy

# Access the service
kubectl port-forward -n default svc/ey-art-orchestrator-service 5020:8080

# Visit http://localhost:5020

# View logs
make k8s-logs

# Cleanup (keeps cluster for reuse)
make k3d-delete
```

### Deploy to Existing Kubernetes Cluster

```bash
# Deploy to current kubectl context
make k8s-deploy

# Port forward to access
kubectl port-forward -n ey-art-orchestrator svc/ey-art-orchestrator-service 5020:8080

# Delete resources
make k8s-delete
```

### Kubernetes Commands

| Command | Description |
|---------|-------------|
| `make k8s-deploy` | Deploy to existing Kubernetes cluster |
| `make k8s-delete` | Delete all resources from cluster |
| `make k8s-logs` | Stream logs from pods |
| `make k3d-cluster-create` | Check if ey-art-cluster is running |
| `make k3d-deploy` | Build, load into k3d, and deploy (requires ey-art-cluster) |
| `make k3d-delete` | Delete resources from k3d cluster |
| `make k3d-cluster-delete` | Delete the entire ey-art-cluster |

### Configuration

Override default settings:

```bash
# Custom namespace
make k8s-deploy K8S_NAMESPACE=my-namespace

# Custom Docker tag
make k3d-deploy DOCKER_TAG=v1.0.0
```

### Resources Created

- **Namespace**: `ey-art-orchestrator`
- **Deployment**: 2 replicas, 256Mi-512Mi memory
- **Service**: ClusterIP on port 8080
- **ConfigMap**: Environment variables

### Environment Variables in Kubernetes

Update `k8/config-map.yaml` to add environment variables:

```yaml
data:
  LLM_ENDPOINT: "https://your-resource.openai.azure.com"
  LLM_DEPLOYMENT_NAME: "gpt-4o"
```

For sensitive data, use Kubernetes Secrets:

```bash
kubectl create secret generic orchestrator-secrets \
  -n ey-art-orchestrator \
  --from-literal=LLM_KEY=your-api-key
```

### Detailed Documentation

See [KUBERNETES.md](KUBERNETES.md) for comprehensive deployment guide including:
- Monitoring and debugging
- Production considerations
- Scaling and resource management
- Health checks and ingress setup
- Troubleshooting

---

## Learn More About ART
For comprehensive documentation about the Agent Runtime (ART) platform, visit: [ART Docs](https://agentruntime.ey.com/)

> Note: You must be connected to the EY Connect Tunnel to access the documentation site.
>

## License

Copyright © 2025 EY. All rights reserved.

## Disclaimer

This starter kit is provided by the Fabric platform team to accelerate your application deployment to our Multi-tenant KaaS cluster only for the scope of Dev/QA environments with no client data.

By using this kit, your team acknowledges and agrees to the following:
- Workspace owner Responsibility: Responsible for the security, compliance and operational integrity of the application and configuration deployed using this starter kit
- Mandatory checks: It is teams’ duty to ensure all code and container images using Fabric portal developer journey workflow pipeline meet the organizational Infosec requirements. This includes, but is not limited to Vulnerability scanning of code (SAST/DAST), OSS and License compliance, Secrets management (no hardcoded secrets in manifest or code)
- Starter kit as a starting point: This starter kits provides a foundational path to app deployment. It is your responsibility to review and ensure that all generated manifests, and codes meets organizational policies and security best policies.