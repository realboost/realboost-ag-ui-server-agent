from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from datetime import datetime
import os
import time

# Track start time for uptime calculation
START_TIME = time.time()

app = FastAPI(
    title="Sample API (Python)",
    description="A Sample Python FastAPI demonstrating Clean Architecture",
    version="1.0.0",
    docs_url="/swagger",
    redoc_url="/redoc",
    openapi_url="/swagger/openapi.json",
)

# Mount static files directory for homepage
static_path = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/", include_in_schema=False)
async def read_index():
    """Serve the homepage."""
    index_path = os.path.join(static_path, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Welcome to Sample API", "docs": "/swagger"}


@app.get("/favicon.ico", include_in_schema=False)
@app.get("/favicon.svg", include_in_schema=False)
async def favicon():
    """Serve the favicon."""
    favicon_svg = os.path.join(static_path, "favicon.svg")
    if os.path.exists(favicon_svg):
        return FileResponse(favicon_svg, media_type="image/svg+xml")
    return FileResponse(favicon_svg)


@app.get("/api/sample", tags=["Sample"])
def get_samples():
    """Get all sample items."""
    return {
        "items": [
            {"id": 1, "name": "Sample 1", "description": "First sample item"},
            {"id": 2, "name": "Sample 2", "description": "Second sample item"},
        ]
    }


@app.get("/api/sample/{item_id}", tags=["Sample"])
def get_sample(item_id: int):
    """Get a specific sample item by ID."""
    return {"id": item_id, "name": f"Sample {item_id}", "description": f"Sample item {item_id}"}


@app.post("/api/sample", tags=["Sample"])
def create_sample(name: str, description: str = None):
    """Create a new sample item."""
    return {
        "id": 3,
        "name": name,
        "description": description,
        "message": "Sample item created successfully",
    }


@app.get("/health")
def health():
    """Health check endpoint for monitoring."""
    uptime_seconds = time.time() - START_TIME
    uptime_str = str(datetime.utcfromtimestamp(uptime_seconds).strftime("%H:%M:%S"))
    
    return {
        "status": "Healthy",
        "service": "Sample API (Python)",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "uptime": uptime_str,
        "environment": os.getenv("ENVIRONMENT", "Production"),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8080, reload=True)
