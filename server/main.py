"""
FastAPI app instance for uvicorn
This module exports the FastAPI app for direct uvicorn loading
"""

from .a2a_server import create_a2a_fastapi_app

# Create and export the app for uvicorn
app = create_a2a_fastapi_app()
