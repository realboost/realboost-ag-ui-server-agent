# Server Startup Fixes

## Issues Fixed

### Issue 1: Missing python-jose Dependency
**Error:**
```
ModuleNotFoundError: No module named 'jose'
```

**Root Cause:** The `python-jose` package was not listed in `requirements.txt` but was imported in `server/auth_middleware.py`.

**Fix:** Added `python-jose[cryptography]>=3.3.0` to `requirements.txt`.

### Issue 2: Corrupted Virtual Environment
**Problem:** The `.venv` directory was pointing to another project's virtual environment path.

**Fix:** Recreated the virtual environment and reinstalled all dependencies.

### Issue 3: Uvicorn Reload Issues  
**Error:**

```
Process SpawnProcess-1:
Traceback (most recent call last):
  ...
  File "/usr/lib/python3.12/importlib/__init__.py", line 90, in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
```

**Root Cause:** Uvicorn's `--reload` mode uses multiprocessing to spawn a subprocess that dynamically imports the app module. The subprocess can encounter issues with:

1. **Working directory context** - The subprocess may not have the same working directory
2. **Python path** - The subprocess's sys.path might differ from the parent process
3. **Import timing** - Module initialization during dynamic import can fail

**Fix:** Updated Makefile to use Python entry point by default, and added factory pattern for reload mode.

## Solution

The Makefile has been updated with two run options:

### Option 1: `make run` (Recommended for Stability)
Uses the Python entry point directly:
```bash
python main.py --host 0.0.0.0 --port 5020
```

**Advantages:**
- Bypasses uvicorn's reload mechanism
- More reliable startup
- Proper initialization flow through main.py
- No subprocess spawning issues

**When to use:**
- Production-like testing
- When stability is more important than hot-reload
- CI/CD pipelines
- Docker containers

### Option 2: `make run-reload` (For Development)
Uses uvicorn with factory pattern:
```bash
uvicorn server.a2a_server:create_a2a_fastapi_app --factory --host 0.0.0.0 --port 5020 --reload
```

**Advantages:**
- Auto-reload on code changes
- Uses factory pattern (more reliable than direct import)
- Better for active development

**When to use:**
- Active development with frequent code changes
- When you need hot-reload functionality

## Verification

Both projects now work correctly:

```bash
# Test import in current project
cd /Users/Matt.Perrins/projects/realboost/realboost-ag-ui-server-agent
python3 -c "from server.main import app; print('✅ Success')"

# Test import in other project  
cd /Users/Matt.Perrins/projects/art/starter-kits/ey-ai-art-agent-orchestrator
python3 -c "from server.main import app; print('✅ Success')"
```

## Setup Steps (If Starting Fresh)

1. **Recreate virtual environment (if corrupted):**
   ```bash
   rm -rf .venv
   python3 -m venv .venv
   ```

2. **Install dependencies:**
   ```bash
   .venv/bin/pip install -r requirements.txt
   # Or use make
   make install
   ```

3. **Verify installation:**
   ```bash
   .venv/bin/python -c "from server.main import app; print('✅ Success')"
   ```

## Quick Start

```bash
# Stable mode (recommended)
make run

# Development mode with hot-reload
make run-reload

# Or use Python directly
python3 main.py --host 0.0.0.0 --port 5020
```

## Technical Details

The factory pattern (`--factory`) tells uvicorn to call the function to create the app instance rather than importing an already-created app object. This ensures:

1. Clean initialization in the subprocess
2. Proper module loading order
3. Better error handling during startup
4. More predictable reload behavior

## Additional Notes

- The `server/a2a_server.py` already has `reload=False` hardcoded in `run_a2a_server()` function
- Using `python3 main.py` respects this design decision
- The `--factory` pattern is the official uvicorn recommendation for complex apps
