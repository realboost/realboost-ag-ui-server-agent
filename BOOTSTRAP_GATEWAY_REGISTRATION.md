# AgentGateway Bootstrap Registration

## ✅ What Happens During Bootstrap

The agent now performs **gateway registration as the FINAL step** of initialization, after all services are ready.

## 🚀 Bootstrap Sequence

### 1. Core Services Initialize
```
🚀 Copilot Server Agent starting...
📡 Environment: development
⚡ A2A Protocol: v0.3.0
```

### 2. Gateway Client Setup
```
============================================================
🌉 AgentGateway Integration
============================================================
Gateway URL: http://localhost:15000
Namespace: default
Auto-register: True

Testing connection to AgentGateway at http://localhost:15000...
✅ AgentGateway UI accessible at http://localhost:15000/ui/
============================================================
```

### 3. Orchestrator & Agents Initialize
```
Creating Azure OpenAI client...
AgentFactory initialized with gateway support
DynamicOrchestrator initialized
✅ Orchestrator Service initialized
```

### 4. **FINAL STEP: Gateway Registration**
```
======================================================================
🌉 Final Step: Registering with AgentGateway
======================================================================
📄 Preparing agent backend registration...
✅ Found agentgateway command at: /usr/local/bin/agentgateway
🔄 Attempting automatic registration via agentgateway command...

📝 Created temporary config: /tmp/tmpXXXXXX.yaml
🚀 Executing: agentgateway -f /tmp/tmpXXXXXX.yaml

======================================================================
🎉 AgentGateway started with backend configuration!
======================================================================
✅ Agent: assistant
✅ Backend: localhost:5020
✅ Gateway Listener: http://localhost:3000
✅ Gateway UI: http://localhost:15000/ui/

💡 Test the setup:
   curl http://localhost:3000/.well-known/agent.json
======================================================================
```

## 🎯 Automatic Registration Logic

The agent intelligently handles different scenarios:

### Scenario 1: AgentGateway Command Available & Not Running

**Agent Action:**
1. Generates gateway config with this agent as backend
2. Creates temporary config file
3. Executes: `agentgateway -f /tmp/config.yaml`
4. Waits 2 seconds to verify startup
5. Confirms gateway is running

**Result:** ✅ Gateway automatically started with agent configured

### Scenario 2: AgentGateway Already Running

**Detection:**
```
⚠️ agentgateway process exited: Address already in use (os error 48)
```

**Agent Action:**
1. Detects port 15000 already in use
2. Generates configuration for manual addition
3. Provides instructions to update existing gateway

**Result:** 📝 Manual configuration displayed

### Scenario 3: AgentGateway Command Not Found

**Detection:**
```
⚠️ 'agentgateway' command not found in PATH
   Install it from: https://agentgateway.dev/docs/quickstart/#binary
```

**Agent Action:**
1. Provides installation instructions
2. Displays configuration for manual setup

**Result:** 📝 Manual configuration displayed

## 📋 Manual Configuration (When Needed)

If automatic registration fails or gateway is already running:

```
📝 Manual configuration required:
======================================================================
✅ AgentGateway Backend Configuration Generated
======================================================================

Save this as 'gateway-config.yaml' and run:
  agentgateway -f gateway-config.yaml

──────────────────────────────────────────────────────────────────────
binds:
- port: 3000
  listeners:
  - routes:
    - policies:
        a2a: {}
        cors:
          allowOrigins:
          - '*'
          allowHeaders:
          - '*'
      backends:
      - host: localhost:5020
──────────────────────────────────────────────────────────────────────

Agent Details:
  Name: assistant
  Backend: localhost:5020
  Protocol: A2A (Agent-to-Agent)
  Gateway Listener: Port 3000

Or add via AgentGateway UI:
  1. Open: http://localhost:15000/ui/backends/
  2. Click 'Add Backend'
  3. Configure:
     - Backend Type: A2A
     - Name: assistant
     - Weight: 1
     - Host: localhost:5020
======================================================================
```

## ✅ Why Registration is Last

**Benefits of Final-Step Registration:**

1. **All Services Ready**
   - Agent endpoints are active
   - Health checks respond correctly
   - A2A protocol fully initialized

2. **Gateway Can Verify**
   - Gateway can immediately check agent health
   - Backend is truly ready to serve requests
   - No race conditions

3. **Clean Startup**
   - Core functionality works even if gateway fails
   - Gateway registration is non-blocking
   - Errors don't prevent agent startup

4. **Better Logging**
   - All initialization logs complete first
   - Gateway registration is clearly identified
   - Easy to spot registration issues

## 🔧 Configuration Options

### Disable Auto-Registration

```bash
# In .env
GATEWAY_REGISTER_ON_STARTUP=false
```

Agent will skip the registration step entirely.

### Disable Gateway Integration

```bash
# In .env
GATEWAY_ENABLED=false
```

Agent won't initialize gateway client at all.

### Custom Gateway URL

```bash
# In .env
GATEWAY_URL=http://gateway.example.com:15000
```

Agent will connect to custom gateway instance.

## 🧪 Testing

### Test Automatic Registration

```bash
# 1. Make sure agentgateway is NOT running
pkill agentgateway

# 2. Start the agent
python main.py

# Watch for "🎉 AgentGateway started with backend configuration!"
```

### Test With Running Gateway

```bash
# 1. Start agentgateway manually first
agentgateway -f existing-config.yaml &

# 2. Start the agent
python main.py

# Watch for "📝 Manual configuration required"
```

### Verify Registration

```bash
# Test agent card via gateway
curl http://localhost:3000/.well-known/agent.json | jq

# Send test message
curl -X POST http://localhost:3000/v1/message:send \
  -H "Content-Type: application/json" \
  -d '{"message": "Test via gateway"}'

# Check gateway UI
open http://localhost:15000/ui/backends/
```

## 🚨 Troubleshooting

### Gateway Starts But Agent Not Accessible

**Cause:** Port mismatch or firewall

**Solution:**
```bash
# Verify agent is running
curl http://localhost:5020/health

# Verify gateway listener
curl http://localhost:3000/.well-known/agent.json

# Check gateway logs
agentgateway -f config.yaml  # Run in foreground to see logs
```

### "Address Already in Use"

**This is Normal!** It means AgentGateway is already running.

**Solution:**
1. Use the displayed configuration
2. Add to existing gateway's config
3. Or use the UI to add backend manually

### Agent Starts But No Gateway Registration

**Cause:** `GATEWAY_REGISTER_ON_STARTUP=false`

**Solution:**
```bash
# Enable in .env
GATEWAY_REGISTER_ON_STARTUP=true
```

### Command Not Found

**Cause:** `agentgateway` not installed or not in PATH

**Solution:**
```bash
# Install agentgateway
# See: https://agentgateway.dev/docs/quickstart/#binary

# Or add to PATH
export PATH=$PATH:/path/to/agentgateway
```

## 📊 Bootstrap Timeline

```
0.0s  → Agent starts
0.1s  → Config loaded
0.2s  → Gateway client initialized
0.3s  → Azure OpenAI client created
0.4s  → Agent factory initialized
0.5s  → Orchestrator initialized
0.6s  → ✅ Orchestrator Service initialized
0.7s  → 🌉 Final Step: Registering with AgentGateway
0.8s  → Checking for agentgateway command
0.9s  → Generating gateway config
1.0s  → Executing agentgateway -f config.yaml
3.0s  → Verifying gateway started
3.1s  → ✅ Registration complete
```

## 🎉 Summary

**The agent now:**
1. ✅ Completes all initialization first
2. ✅ Registers with gateway as FINAL step
3. ✅ Automatically uses `agentgateway` command if available
4. ✅ Starts gateway with agent pre-configured
5. ✅ Handles already-running gateway gracefully
6. ✅ Provides fallback configuration if needed
7. ✅ Never blocks agent startup on gateway issues

**You get:**
- 🚀 Fully automatic setup (when gateway command available)
- 📋 Clear manual instructions (when needed)
- ✅ Production-ready defaults
- 🎯 Zero-configuration experience

**Just start the agent and it handles the rest!** 🎊
