# Quick Start Guide

## Server Fixed! ✅

All errors have been resolved. The server is ready to run.

## Start the Server

### Option 1: Stable Mode (Recommended)
```bash
make run
```
or
```bash
python3 main.py --host 0.0.0.0 --port 5020
```

### Option 2: Development with Auto-Reload
```bash
make run-reload
```

## Access Points

Once running, access the server at:

- **Status Page:** http://localhost:5020/
- **API Docs:** http://localhost:5020/api
- **Health Check:** http://localhost:5020/health

## What Was Fixed?

1. ✅ Added missing `python-jose` dependency to `requirements.txt`
2. ✅ Recreated corrupted virtual environment
3. ✅ Installed all dependencies
4. ✅ Updated Makefile with stable and reload run modes

## Common Commands

```bash
# Install dependencies
make install

# Run server (stable)
make run

# Run with hot-reload
make run-reload

# Run tests
make test

# Build Docker image
make build

# View all options
make help
```

## Troubleshooting

### If you see "Module not found" errors:
```bash
# Reinstall dependencies
rm -rf .venv
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### If the port is already in use:
```bash
# Run on a different port
python3 main.py --host 0.0.0.0 --port 5021
```

### Check imports work:
```bash
.venv/bin/python -c "from server.main import app; print('✅ Success')"
```

## Documentation

- Full fix details: `docs/SERVER_FIX.md`
- Main README: `README.md`
- Configuration: `.env.example`

## Need Help?

Run `make info` for detailed command information.
