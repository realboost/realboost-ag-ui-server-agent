# AgentGateway Configuration for This Agent

## Overview

This agent automatically generates the correct **AgentGateway configuration** on startup. AgentGateway uses file-based configuration (`config.yaml`), not REST API registration.

## Quick Start

### 1. Start This Agent

```bash
python main.py
```

The agent will display the configuration you need to add to AgentGateway.

### 2. Expected Output

```
============================================================
🌉 AgentGateway Integration
============================================================
Gateway URL: http://localhost:15000
Namespace: default
Auto-register: True

Testing connection to AgentGateway at http://localhost:15000...
✅ AgentGateway UI accessible at http://localhost:15000/ui/

📝 Generating AgentGateway configuration...
📄 Creating agent configuration for AgentGateway...
======================================================================
✅ AgentGateway Backend Configuration Generated
======================================================================

Add this configuration to your AgentGateway config.yaml:

──────────────────────────────────────────────────────────────────────
binds:
- port: 3000
  listeners:
  - routes:
    - policies:
        a2a: {}
      backends:
      - host: localhost:5020
──────────────────────────────────────────────────────────────────────

Agent Details:
  Name: assistant
  Backend: localhost:5020
  Protocol: A2A (Agent-to-Agent)
  Gateway Listener: Port 3000 (configure as needed)

Alternatively, add via AgentGateway UI:
  1. Open: http://localhost:15000/ui/backends/
  2. Click 'Add Backend'
  3. Configure:
     - Type: A2A Agent
     - Host: localhost
     - Port: 5020
======================================================================
```

## Method 1: Add to AgentGateway config.yaml (Recommended)

### Step 1: Copy the Generated Configuration

From the startup output, copy the YAML configuration between the lines.

### Step 2: Update AgentGateway config.yaml

Add or merge the configuration into your AgentGateway's `config.yaml`:

```yaml
# config.yaml for agentgateway
binds:
- port: 3000  # Gateway listener port
  listeners:
  - routes:
    - policies:
        a2a: {}  # Mark as A2A protocol traffic
      backends:
      - host: localhost:5020  # This agent's backend
```

### Step 3: Restart AgentGateway

```bash
agentgateway -f config.yaml
```

The gateway will reload with the new backend configuration.

## Method 2: Add Via UI (Alternative)

### Step 1: Open AgentGateway UI

```bash
open http://localhost:15000/ui/backends/
```

### Step 2: Click "Add Backend"

### Step 3: Configure Backend

Fill in the form:
- **Backend Type**: A2A Agent
- **Name**: assistant (or custom name)
- **Weight**: 1
- **Route**: Select your route
- **Host**: localhost
- **Port**: 5020 (or your agent's port)

### Step 4: Save

Click "Add A2A Backend" to save the configuration.

## Complete AgentGateway Example

Here's a full `config.yaml` example with this agent configured:

```yaml
# agentgateway config.yaml
config:
  logging:
    format: json
    fields:
      add:
        backend: backend

binds:
- port: 3000
  listeners:
  - routes:
    - policies:
        # Mark as A2A protocol traffic
        a2a: {}
        # Optional: Enable CORS for UI playground
        cors:
          allowOrigins:
            - "*"
          allowHeaders:
            - "*"
      backends:
      - host: localhost:5020  # This agent
```

## Verify Configuration

### 1. Check Gateway Status

```bash
# Gateway should show no errors
agentgateway -f config.yaml
```

### 2. Test Agent Card Endpoint

```bash
# Should return agent card via gateway
curl http://localhost:3000/.well-known/agent.json | jq
```

Expected response:
```json
{
  "name": "Copilot Server Agent",
  "description": "Copilot Server Agent with A2A Protocol and AG-UI streaming support",
  "protocolVersion": "0.3.0",
  "url": "http://localhost:3000",
  "capabilities": {},
  "skills": []
}
```

### 3. Send Test Message

```bash
# Send a message through the gateway
curl -X POST http://localhost:3000/v1/message:send \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello via AgentGateway"}'
```

### 4. Use Gateway UI Playground

1. Open: http://localhost:15000/ui/playground/
2. Select your listener (port 3000)
3. Select A2A target
4. Click "Connect"
5. Send a test message

## Architecture

```
┌─────────────────────────┐
│  Client Application     │
└──────────┬──────────────┘
           │
           ▼
┌─────────────────────────┐
│  AgentGateway           │
│  Port 15000 (UI)        │
│  Port 3000 (Listener)   │
└──────────┬──────────────┘
           │
           ▼ A2A Protocol
┌─────────────────────────┐
│  This Agent (Backend)   │
│  Port 5020              │
│  - A2A: /v1/message:send│
│  - AG-UI: /agui         │
│  - Health: /health      │
│  - Card: /.well-known/  │
└─────────────────────────┘
```

## Configuration Options

### Change Agent Port

If your agent runs on a different port, update `.env`:

```bash
PORT=8080  # Agent will run on 8080
```

The generated configuration will automatically use the correct port.

### Change Gateway Listener Port

In AgentGateway `config.yaml`, change the listener port:

```yaml
binds:
- port: 8000  # Use port 8000 instead of 3000
  listeners:
  - routes:
    # ... rest of config
```

### Multiple Agents

Add multiple agents as separate backends:

```yaml
binds:
- port: 3000
  listeners:
  - routes:
    - policies:
        a2a: {}
      backends:
      - host: localhost:5020  # Agent 1
      - host: localhost:5021  # Agent 2
      - host: localhost:5022  # Agent 3
```

Or use different routes for each agent:

```yaml
binds:
- port: 3000
  listeners:
  - routes:
    - name: agent1
      match:
        path: /agent1/
      policies:
        a2a: {}
      backends:
      - host: localhost:5020
    
    - name: agent2
      match:
        path: /agent2/
      policies:
        a2a: {}
      backends:
      - host: localhost:5021
```

## Troubleshooting

### Configuration Not Working

**Symptom**: Gateway doesn't proxy requests to agent

**Solution**:
1. Check AgentGateway logs for errors
2. Verify agent is running on correct port
3. Test agent directly: `curl http://localhost:5020/health`
4. Verify gateway config syntax: `agentgateway -f config.yaml --validate`

### Agent Not Accessible via Gateway

**Symptom**: 404 or connection errors

**Solution**:
1. Check `host:port` in gateway config matches agent
2. Verify A2A policy is set: `a2a: {}`
3. Check firewall/network between gateway and agent
4. Test direct connection: `curl http://localhost:5020/.well-known/agent-card.json`

### UI Not Showing Backend

**Symptom**: Backend doesn't appear in UI

**Solution**:
1. Restart gateway after config change
2. Check UI at http://localhost:15000/ui/backends/
3. Verify config.yaml syntax is correct
4. Check gateway logs for configuration errors

## Disable Configuration Generation

If you don't want the configuration generated on startup:

```bash
# In .env
GATEWAY_ENABLED=false
```

Or:

```bash
# Keep gateway enabled but skip config generation
GATEWAY_REGISTER_ON_STARTUP=false
```

## Advanced Configuration

### Load Balancing

Add multiple instances of your agent:

```yaml
backends:
- host: localhost:5020  # Instance 1
  weight: 1
- host: localhost:5021  # Instance 2
  weight: 1
- host: localhost:5022  # Instance 3
  weight: 2  # Gets 2x more traffic
```

### Health Checks

AgentGateway automatically checks backend health:

```yaml
backends:
- host: localhost:5020
  healthCheck:
    enabled: true
    path: /health
    interval: 30s
```

### TLS/HTTPS

For production, use TLS:

```yaml
backends:
- host: agent.example.com:443
  tls:
    enabled: true
    verify: true
```

## Production Deployment

### 1. Use Kubernetes

With kgateway, backends are discovered automatically via labels:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: copilot-agent
  labels:
    app: copilot-agent
  annotations:
    kgateway.dev/appProtocol: "a2a"
spec:
  selector:
    app: copilot-agent
  ports:
  - port: 80
    targetPort: 5020
```

### 2. Use Environment Variables

Configure via environment:

```yaml
backends:
- host: ${AGENT_HOST}:${AGENT_PORT}
```

### 3. Use Config Management

Store config in:
- ConfigMaps (Kubernetes)
- Secrets (for sensitive data)
- Git repository
- Configuration management tools

## References

- [AgentGateway Documentation](https://agentgateway.dev/docs/)
- [A2A Protocol Specification](https://agentgateway.dev/docs/agent/a2a/)
- [AgentGateway Configuration](https://agentgateway.dev/docs/configuration/)
- [Backend Configuration](https://agentgateway.dev/docs/configuration/backends/)

---

**The agent now generates the correct AgentGateway configuration automatically!** 🎉
