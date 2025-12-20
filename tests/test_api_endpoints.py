"""
Comprehensive tests for A2A API endpoints (/invoke, /tasks) and homepage
"""

import pytest
import time
from fastapi.testclient import TestClient


class TestInvokeEndpoint:
    """Tests for POST /invoke endpoint"""
    
    def test_invoke_endpoint_success(self):
        """Test successful task invocation"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.post(
            "/invoke",
            json={
                "input": {
                    "message": "What is 2+2?"
                }
            }
        )
        
        # 202 Accepted is the correct status for async task creation
        assert response.status_code == 202
        data = response.json()
        
        # Check response structure
        assert "task_id" in data
        assert "status" in data
        assert "task_url" in data
        
        # Status can be either a string or a dict with 'state' key
        status = data["status"]
        if isinstance(status, dict):
            assert "state" in status
            assert status["state"] in ["running", "completed", "failed", "working"]
        else:
            assert status in ["working", "completed", "failed", "running"]
        
        # Task URL should be properly formatted
        assert "/tasks/" in data["task_url"]
        assert data["task_id"] in data["task_url"]
    
    def test_invoke_endpoint_with_different_messages(self):
        """Test invoke with various message types"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        messages = [
            "Hello",
            "What is the weather?",
            "Tell me about AI",
            "Calculate 10 * 5"
        ]
        
        for msg in messages:
            response = client.post(
                "/invoke",
                json={"input": {"message": msg}}
            )
            assert response.status_code == 202  # Async task creation
            assert "task_id" in response.json()
    
    def test_invoke_endpoint_missing_message(self):
        """Test invoke fails with missing message"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.post(
            "/invoke",
            json={"input": {}}
        )
        
        # Should return 422 for validation error
        assert response.status_code == 422


class TestTasksEndpoint:
    """Tests for GET /tasks/{task_id} endpoint"""
    
    def test_get_task_after_creation(self):
        """Test retrieving a task by ID after creation"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        # First create a task
        invoke_response = client.post(
            "/invoke",
            json={"input": {"message": "Test task retrieval"}}
        )
        
        assert invoke_response.status_code == 202  # Async task creation
        task_data = invoke_response.json()
        task_id = task_data["task_id"]
        
        # Now retrieve the task
        get_response = client.get(f"/tasks/{task_id}")
        
        assert get_response.status_code == 200
        task = get_response.json()
        
        # Verify task structure
        assert task["id"] == task_id
        assert "status" in task
        # Status can be string or dict
        status = task["status"]
        if isinstance(status, dict):
            assert "state" in status
        # else: status is a string which is fine too
    
    def test_get_task_not_found(self):
        """Test retrieving non-existent task returns 404"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/tasks/non-existent-task-id-12345")
        
        assert response.status_code == 404
    
    def test_get_multiple_tasks(self):
        """Test retrieving multiple different tasks"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        # Create multiple tasks
        task_ids = []
        for i in range(3):
            response = client.post(
                "/invoke",
                json={"input": {"message": f"Test message {i}"}}
            )
            assert response.status_code == 202  # Async task creation
            task_ids.append(response.json()["task_id"])
        
        # Retrieve each task
        for task_id in task_ids:
            response = client.get(f"/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()["id"] == task_id


class TestHomepage:
    """Tests for the homepage / endpoint"""
    
    def test_homepage_returns_html(self):
        """Test homepage returns HTML"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
    
    def test_homepage_contains_key_content(self):
        """Test homepage contains expected content"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/")
        html = response.text
        
        # Check for key elements
        assert "orchestrator" in html.lower() or "agent" in html.lower()
        assert "status" in html.lower()
    
    def test_homepage_includes_api_info(self):
        """Test homepage references API documentation"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/")
        html = response.text
        
        # Should have API reference
        assert "/api" in html or "swagger" in html.lower() or "openapi" in html.lower()


class TestHealthEndpoint:
    """Tests for /health endpoint"""
    
    def test_health_endpoint_returns_json(self):
        """Test health endpoint returns JSON"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/health")
        
        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]
    
    def test_health_endpoint_structure(self):
        """Test health endpoint has expected structure"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/health")
        data = response.json()
        
        assert "status" in data
        assert "timestamp" in data
        assert data["status"] in ["UP", "DEGRADED", "DOWN"]
    
    def test_health_endpoint_subsystems(self):
        """Test health endpoint includes subsystem information"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/health")
        data = response.json()
        
        # Should include subsystem details
        assert "subsystems" in data or "azure_openai" in data or "components" in data


class TestStatusEndpoint:
    """Tests for /status endpoint"""
    
    def test_status_endpoint_accessible(self):
        """Test status endpoint is accessible"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/status")
        
        assert response.status_code == 200
    
    def test_status_endpoint_returns_html(self):
        """Test status endpoint returns HTML (it's a dashboard page)"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/status")
        
        # /status is an HTML dashboard, not JSON
        assert "text/html" in response.headers["content-type"]
        assert "status" in response.text.lower() or "orchestrator" in response.text.lower()


class TestSwaggerEndpoint:
    """Tests for /api (Swagger UI) endpoint"""
    
    def test_swagger_endpoint_accessible(self):
        """Test Swagger UI endpoint is accessible"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/api")
        
        assert response.status_code == 200
    
    def test_swagger_returns_html(self):
        """Test Swagger UI returns HTML"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/api")
        
        assert "text/html" in response.headers["content-type"]
    
    def test_swagger_contains_swagger_ui(self):
        """Test Swagger page contains Swagger UI elements"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/api")
        html = response.text
        
        # Should reference OpenAPI or Swagger
        assert "swagger" in html.lower() or "openapi" in html.lower()


class TestOpenAPIEndpoint:
    """Tests for /openapi.json endpoint"""
    
    def test_openapi_spec_accessible(self):
        """Test OpenAPI spec endpoint is accessible"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/openapi.json")
        
        assert response.status_code == 200
    
    def test_openapi_spec_is_valid_json(self):
        """Test OpenAPI spec returns valid JSON"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/openapi.json")
        
        assert "application/json" in response.headers["content-type"]
        spec = response.json()
        assert isinstance(spec, dict)
    
    def test_openapi_spec_structure(self):
        """Test OpenAPI spec has valid structure"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/openapi.json")
        spec = response.json()
        
        # Check OpenAPI spec structure
        assert "openapi" in spec
        assert "info" in spec
        assert "paths" in spec
    
    def test_openapi_spec_includes_invoke_endpoint(self):
        """Test OpenAPI spec documents /invoke endpoint"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        response = client.get("/openapi.json")
        spec = response.json()
        
        paths = spec.get("paths", {})
        
        # Should include /invoke endpoint
        assert any("/invoke" in path for path in paths.keys())


class TestEndToEndWorkflow:
    """End-to-end tests for complete workflows"""
    
    def test_create_and_retrieve_task_workflow(self):
        """Test complete workflow of creating and retrieving a task"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        # Step 1: Create a task
        create_response = client.post(
            "/invoke",
            json={"input": {"message": "What is AI?"}}
        )
        assert create_response.status_code == 202  # Async task creation
        task_id = create_response.json()["task_id"]
        
        # Step 2: Retrieve the task immediately
        get_response = client.get(f"/tasks/{task_id}")
        assert get_response.status_code == 200
        task = get_response.json()
        assert task["id"] == task_id
        
        # Step 3: Verify task has status
        assert "status" in task
    
    def test_multiple_concurrent_tasks(self):
        """Test handling multiple tasks concurrently"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        # Create multiple tasks
        task_ids = []
        for i in range(5):
            response = client.post(
                "/invoke",
                json={"input": {"message": f"Task {i}: Tell me something interesting"}}
            )
            assert response.status_code == 202  # Async task creation
            task_ids.append(response.json()["task_id"])
        
        # Verify all tasks exist
        for task_id in task_ids:
            response = client.get(f"/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()["id"] == task_id
    
    def test_navigation_between_endpoints(self):
        """Test navigating between different endpoints"""
        from server.a2a_server import create_a2a_fastapi_app
        
        app = create_a2a_fastapi_app()
        client = TestClient(app)
        
        # Homepage
        response = client.get("/")
        assert response.status_code == 200
        
        # Health check
        response = client.get("/health")
        assert response.status_code == 200
        
        # Status
        response = client.get("/status")
        assert response.status_code == 200
        
        # API docs
        response = client.get("/api")
        assert response.status_code == 200
        
        # OpenAPI spec
        response = client.get("/openapi.json")
        assert response.status_code == 200
