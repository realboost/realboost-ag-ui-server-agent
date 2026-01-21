.PHONY: help info venv install install-dev run test test-coverage clean build docker-build docker-run docker-stop params lint format k8s-deploy k8s-delete k8s-logs k3d-cluster-create k3d-deploy k3d-delete k3d-cluster-delete all check-python

# Default target - show help when just running 'make'
.DEFAULT_GOAL := help

# Variables
PROJECT_NAME := copilot-server-agent
DOCKER_IMAGE := copilot-server-agent
DOCKER_REGISTRY ?= localhost:5000
DOCKER_TAG ?= latest
DOCKER_FULL_IMAGE := $(DOCKER_REGISTRY)/$(DOCKER_IMAGE):$(DOCKER_TAG)
PYTHON := python3
PIP := $(PYTHON) -m pip
PYTEST := pytest
HOST := 0.0.0.0
PORT := 5020
SOURCES := server
K8S_NAMESPACE ?= default
K8S_DEPLOYMENT_NAME := copilot-server-agent

# Default target
help:
	@echo "═══════════════════════════════════════════════════════════════════════════════"
	@echo "                 Copilot Server Agent - Build Automation"
	@echo "═══════════════════════════════════════════════════════════════════════════════"
	@echo "Available targets:"
	@echo "  make help             - Show this help message"
	@echo "  make info             - Show detailed command information"
	@echo "  make venv             - Create virtual environment for project"
	@echo "  make install          - Install Python dependencies"
	@echo "  make build            - Build Docker image"
	@echo "  make run              - Run the FastAPI application locally (stable)"
	@echo "  make run-reload       - Run with auto-reload (development)"
	@echo "  make test             - Run unit tests"
	@echo "  make test-coverage    - Run tests with code coverage report"
	@echo "  make clean            - Remove Python cache files and artifacts"
	@echo "  make docker-build     - Build Docker image"
	@echo "  make docker-run       - Run Docker container"
	@echo "  make docker-stop      - Stop running Docker containers"
	@echo "  make params           - Configure parameters in Null Platform (Fabric)"
	@echo "  make lint             - Run linting checks"
	@echo "  make format           - Format code"
	@echo "  make k8s-deploy       - Deploy to Kubernetes"
	@echo "  make k8s-delete       - Delete from Kubernetes"
	@echo "  make k8s-logs         - View Kubernetes logs"
	@echo "  make k3d-cluster-create - Check if copilot-cluster exists"
	@echo "  make k3d-deploy       - Deploy to copilot-cluster (requires running cluster)"
	@echo "  make k3d-delete       - Delete from k3d cluster"
	@echo "  make k3d-cluster-delete - Delete the entire copilot-cluster"
	@echo ""
	@echo "Environment variables:"
	@echo "  DOCKER_TAG=$(DOCKER_TAG)"
	@echo "  PORT=$(PORT)"
	@echo "  K8S_NAMESPACE=$(K8S_NAMESPACE)"
	@echo ""
	@echo "For detailed information: make info"

# Detailed information
info:
	@echo "═══════════════════════════════════════════════════════════════════════════════"
	@echo "          EY AI ART Agent Orchestrator - Detailed Command Information"
	@echo "═══════════════════════════════════════════════════════════════════════════════"
	@echo ""
	@echo "📦 DEPENDENCY MANAGEMENT"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make install"
	@echo "    Installs Python dependencies from requirements.txt"
	@echo "    Requires: Python 3.12+"
	@echo "    Time: ~10-30 seconds (first run)"
	@echo ""
	@echo "🔨 BUILD COMMANDS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make build"
	@echo "    Builds Docker image for the application"
	@echo "    Requires: Docker"
	@echo "    Output: Docker image '$(DOCKER_IMAGE):$(DOCKER_TAG)'"
	@echo "    Time: ~1-3 minutes (first build)"
	@echo ""
	@echo "🧪 TESTING COMMANDS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make test"
	@echo "    Runs all unit tests using pytest"
	@echo "    Requires: Python, pytest"
	@echo "    Output: Test results summary"
	@echo ""
	@echo "  make test-coverage"
	@echo "    Runs tests and generates code coverage reports"
	@echo "    Requires: Python, pytest, pytest-cov"
	@echo "    Output: Coverage reports in htmlcov/ and coverage.xml"
	@echo ""
	@echo "🚀 RUN COMMANDS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make run"
	@echo "    Runs the A2A Orchestrator server locally (stable mode)"
	@echo "    Requires: Python"
	@echo "    Features: Uses Python entry point for reliable startup"
	@echo "    URL: http://localhost:$(PORT)"
	@echo "    API: http://localhost:$(PORT)/api"
	@echo "    Health: http://localhost:$(PORT)/health"
	@echo "    Stop: Ctrl+C"
	@echo ""
	@echo "  make run-reload"
	@echo "    Runs the server with auto-reload (development mode)"
	@echo "    Requires: Python, uvicorn"
	@echo "    Features: Hot-reload on code changes using factory pattern"
	@echo "    Note: More reliable than direct module import for reload"
	@echo "    Stop: Ctrl+C"
	@echo ""
	@echo "🐳 DOCKER COMMANDS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make docker-build"
	@echo "    Builds Docker image for the application with uvicorn"
	@echo "    Requires: Docker"
	@echo "    Output: Docker image '$(DOCKER_IMAGE):$(DOCKER_TAG)'"
	@echo ""
	@echo "  make docker-run"
	@echo "    Runs the application in a Docker container with uvicorn"
	@echo "    Requires: Docker, make docker-build"
	@echo "    Port mapping: localhost:$(PORT) -> container:8080"
	@echo "    URL: http://localhost:$(PORT)"
	@echo "    API: http://localhost:$(PORT)/api"
	@echo "    Health: http://localhost:$(PORT)/health"
	@echo "    Stop: Ctrl+C"
	@echo ""
	@echo "  make docker-stop"
	@echo "    Stops running Docker containers"
	@echo "    Requires: Docker"
	@echo ""
	@echo "☸️  KUBERNETES DEPLOYMENT"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make k8s-deploy"
	@echo "    Deploys orchestrator to existing Kubernetes cluster"
	@echo "    Requires: kubectl, existing cluster context"
	@echo "    Namespace: $(K8S_NAMESPACE)"
	@echo "    Resources: Namespace, Deployment, Service, ConfigMap"
	@echo ""
	@echo "  make k8s-delete"
	@echo "    Deletes all Kubernetes resources"
	@echo "    Removes: All resources in $(K8S_NAMESPACE) namespace"
	@echo ""
	@echo "  make k8s-logs"
	@echo "    Streams logs from Kubernetes pods"
	@echo "    Follows last 100 lines with -f (follow)"
	@echo ""
	@echo "  make k3d-cluster-create"
	@echo "    Checks if ey-art-cluster exists and is running"
	@echo "    Requires: k3d"
	@echo "    Note: Does not create the cluster (managed externally)"
	@echo ""
	@echo "  make k3d-deploy"
	@echo "    Builds image, loads into k3d, and deploys"
	@echo "    Requires: k3d, kubectl, Docker, ey-art-cluster must be running"
	@echo "    Automatically loads Docker image into cluster"
	@echo ""
	@echo "  make k3d-delete"
	@echo "    Deletes resources from k3d cluster"
	@echo "    Note: Does not delete the cluster itself"
	@echo ""
	@echo "  make k3d-cluster-delete"
	@echo "    Deletes the entire ey-art-cluster"
	@echo "    Warning: This removes the cluster completely"
	@echo ""
	@echo "✨ CODE QUALITY"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make lint"
	@echo "    Checks code quality using ruff (if installed)"
	@echo "    Requires: ruff"
	@echo ""
	@echo "  make format"
	@echo "    Formats code using black and ruff (if installed)"
	@echo "    Requires: black, ruff"
	@echo ""
	@echo "🧹 CLEANUP COMMANDS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  make clean"
	@echo "    Removes Python cache files, __pycache__, .pyc, etc."
	@echo ""
	@echo "📚 COMMON WORKFLOWS"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@echo "  Development:"
	@echo "    make install && make run"
	@echo ""
	@echo "  Testing:"
	@echo "    make test-coverage"
	@echo "    open htmlcov/index.html"
	@echo ""
	@echo "  Docker:"
	@echo "    make build && make docker-run"
	@echo ""
	@echo "  k3d Local Cluster:"
	@echo "    make k3d-deploy"
	@echo "    kubectl port-forward -n $(K8S_NAMESPACE) svc/ey-art-orchestrator-service 5020:8080"
	@echo "    make k8s-logs"
	@echo ""
	@echo "  CI/CD pipeline:"
	@echo "    make clean && make install && make test && make build"
	@echo ""
	@echo "📊 CURRENT CONFIGURATION"
	@echo "────────────────────────────────────────────────────────────────────────────────"
	@if command -v $(PYTHON) >/dev/null 2>&1; then \
		echo "  Python: Installed ($(PYTHON))"; \
		$(PYTHON) --version | sed 's/^/    Version: /'; \
	else \
		echo "  Python: Not found"; \
	fi
	@if command -v docker >/dev/null 2>&1; then \
		echo "  Docker: Installed"; \
		docker --version | sed 's/^/    /'; \
	else \
		echo "  Docker: Not found"; \
	fi
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════════════════"


venv:
	@if [ -d ".venv" ]; then \
		echo "✅ Virtual environment already exists at .venv"; \
		echo "Activate with: source .venv/bin/activate"; \
	else \
		echo "Creating virtual environment..."; \
		$(PYTHON) -m venv .venv; \
		echo "✅ Virtual environment created at .venv"; \
		echo "Activate with: source .venv/bin/activate"; \
	fi

# Check if Python is installed
check-python:
	@if ! command -v $(PYTHON) >/dev/null 2>&1; then \
		echo "❌ Error: Python not found"; \
		echo ""; \
		echo "Please install Python 3.12+:"; \
		echo "  macOS:   brew install python@3.12"; \
		echo "  Linux:   apt-get install python3"; \
		echo "  Windows: https://www.python.org/downloads/"; \
		exit 1; \
	fi

install: check-python
	@echo "Installing Python dependencies..."
	@if [ -d ".venv" ]; then \
		.venv/bin/pip install -r requirements.txt; \
	else \
		$(PIP) install -r requirements.txt; \
	fi
	@echo "✅ Dependencies installed successfully"

install-dev: install
	@if [ -d ".venv" ]; then \
		.venv/bin/pip install -r requirements.dev.txt; \
	else \
		$(PIP) install -r requirements.dev.txt; \
	fi

run: check-python
	@echo "🚀 Starting EY.ai AG-UI Agent Server..."
	@echo "🎯 Microsoft Agent Framework integration"
	@echo "📍 Local Development Mode"
	@echo "-" | head -c 50
	@echo ""
	@echo "🌐 Server will be available at:"
	@echo "   • Status Page:  http://localhost:$(PORT)/"
	@echo "   • API Docs:     http://localhost:$(PORT)/api"
	@echo "   • Health Check: http://localhost:$(PORT)/health"
	@echo ""
	@echo "🔄 Using Python entry point for reliable startup"
	@echo ""
	@if [ -d ".venv" ]; then \
		.venv/bin/python main.py --host $(HOST) --port $(PORT); \
	else \
		$(PYTHON) main.py --host $(HOST) --port $(PORT); \
	fi

run-reload: check-python
	@echo "🚀 Starting EY.ai AG-UI Agent Server with auto-reload..."
	@echo "🎯 Microsoft Agent Framework integration"
	@echo "📍 Development Mode with Hot Reload"
	@echo "-" | head -c 50
	@echo ""
	@echo "🌐 Server will be available at:"
	@echo "   • Status Page:  http://localhost:$(PORT)/"
	@echo "   • API Docs:     http://localhost:$(PORT)/api"
	@echo "   • Health Check: http://localhost:$(PORT)/health"
	@echo ""
	@echo "⚡ Auto-reload enabled - server will restart on code changes"
	@echo ""
	@if [ -d ".venv" ]; then \
		.venv/bin/uvicorn server.a2a_server:create_a2a_fastapi_app --factory --host $(HOST) --port $(PORT) --reload; \
	else \
		uvicorn server.a2a_server:create_a2a_fastapi_app --factory --host $(HOST) --port $(PORT) --reload; \
	fi

test: check-python install-dev
	@echo "Running tests..."
	@if [ -d ".venv" ]; then \
		PYTHONPATH=. .venv/bin/pytest -q tests/; \
	else \
		PYTHONPATH=. $(PYTEST) -q tests/; \
	fi
	@echo "✅ Tests completed"

test-coverage: check-python install-dev
	@echo "Running tests with coverage..."
	@if [ -d ".venv" ]; then \
		PYTHONPATH=. .venv/bin/pytest -v --cov=$(SOURCES) --cov-report=xml --cov-report=html --cov-report=term tests/; \
	else \
		PYTHONPATH=. $(PYTEST) -v --cov=$(SOURCES) --cov-report=xml --cov-report=html --cov-report=term tests/; \
	fi
	@echo ""
	@echo "✅ Coverage report generated:"
	@echo "  - HTML: htmlcov/index.html"
	@echo "  - XML: coverage.xml"

clean:
	@echo "Cleaning Python artifacts..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "coverage.xml" -delete 2>/dev/null || true
	@find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "✅ Cleanup complete"

docker-build:
	@echo "Building Docker image: $(DOCKER_IMAGE):$(DOCKER_TAG)"
	@docker build -t $(DOCKER_IMAGE):$(DOCKER_TAG) .
	@echo "✅ Docker image built successfully"
	@echo ""
	@echo "To run the image:"
	@echo "  make docker-run"

build: docker-build

docker-run:
	@echo "🐳 Running Docker container: $(DOCKER_IMAGE)"
	@echo "📍 Container Mode (port mapping: $(PORT):8080)"
	@echo "-" | head -c 50
	@echo ""
	@echo "🌐 Server will be available at:"
	@echo "   • Status Page:  http://localhost:$(PORT)/"
	@echo "   • API Docs:     http://localhost:$(PORT)/api"
	@echo "   • Health Check: http://localhost:$(PORT)/health"
	@echo ""
	@echo "⏹️  Stop with: Ctrl+C or 'make docker-stop'"
	@echo ""
	@docker run --rm -p $(PORT):8080 --name $(DOCKER_IMAGE) $(DOCKER_IMAGE):$(DOCKER_TAG)

docker-stop:
	@echo "Stopping Docker container..."
	@docker stop $(DOCKER_IMAGE) 2>/dev/null || true
	@echo "✅ Container stopped"

lint:
	@if command -v ruff >/dev/null 2>&1; then \
		echo "Running linting checks..."; \
		ruff check app tests; \
		echo "✅ Linting complete"; \
	else \
		echo "⚠️  Warning: ruff not installed."; \
		echo "   Install with: pip install ruff"; \
	fi

format:
	@if command -v black >/dev/null 2>&1; then \
		echo "Formatting code with black..."; \
		black app tests; \
	else \
		echo "⚠️  Warning: black not installed."; \
		echo "   Install with: pip install black"; \
	fi
	@if command -v ruff >/dev/null 2>&1; then \
		echo "Auto-fixing with ruff..."; \
		ruff check --fix app tests; \
	fi
	@echo "✅ Formatting complete"

# Configure parameters in Null Platform (Fabric)
# Usage: make params [NRN=your-nrn] or make params ARGS="--nrn your-nrn"
params:
	@echo "🔧 Configuring parameters in Null Platform..."
	@echo ""
	@chmod +x scripts/configure-parameters.sh
	@if [ -n "$(NRN)" ]; then \
		./scripts/configure-parameters.sh --nrn "$(NRN)"; \
	elif [ -n "$(ARGS)" ]; then \
		./scripts/configure-parameters.sh $(ARGS); \
	else \
		./scripts/configure-parameters.sh; \
	fi

k8s-deploy:
	@echo "🚀 Deploying to Kubernetes..."
	@echo "Namespace: $(K8S_NAMESPACE)"
	@echo "Image: $(DOCKER_IMAGE):$(DOCKER_TAG)"
	@echo ""
	@kubectl apply -f k8/ 
	@echo ""
	@echo "✅ Deployment created"
	@echo ""
	@echo "Check status:"
	@echo "  kubectl get pods -n $(K8S_NAMESPACE)"
	@echo "  kubectl get svc -n $(K8S_NAMESPACE)"
	@echo "  make k8s-logs"
	@echo ""
	@echo "Port forward to access locally:"
	@echo "  kubectl port-forward -n $(K8S_NAMESPACE) svc/ey-art-orchestrator-service 5020:8080"

k8s-delete:
	@echo "Deleting from Kubernetes..."
	@kubectl delete -f k8/ 2>/dev/null || true
	@echo "✅ Resources deleted"

k8s-logs:
	@echo "📋 Fetching logs from Kubernetes..."
	@echo "Namespace: $(K8S_NAMESPACE)"
	@echo "Deployment: $(K8S_DEPLOYMENT_NAME)"
	@echo ""
	@kubectl logs -n $(K8S_NAMESPACE) -l app=$(K8S_DEPLOYMENT_NAME) --tail=100 -f

k3d-cluster-create:
	@echo "🔍 Checking for ey-art-cluster..."
	@echo ""
	@if k3d cluster list 2>/dev/null | grep -q ey-art-cluster; then \
		echo "✅ ey-art-cluster is running"; \
		echo ""; \
		k3d cluster list | grep ey-art-cluster; \
		echo ""; \
		echo "Next steps:"; \
		echo "  make k3d-deploy    - Deploy orchestrator"; \
		echo "  kubectl get nodes  - Verify cluster"; \
	else \
		echo "❌ ey-art-cluster not found"; \
		echo ""; \
		echo "The ey-art-cluster must be created externally."; \
		echo "This is typically managed by the ART platform."; \
		echo ""; \
		echo "If you need to create it manually for testing:"; \
		echo "  k3d cluster create ey-art-cluster \\"; \
		echo "    --port \"5020:8080@loadbalancer\" \\"; \
		echo "    --port \"5432:5432@loadbalancer\" \\"; \
		echo "    --agents 2"; \
		exit 1; \
	fi

k3d-deploy: docker-build
	@echo "🚀 Deploying to k3d cluster..."
	@echo ""
	@echo "1️⃣  Checking for ey-art-cluster..."
	@if ! k3d cluster list 2>/dev/null | grep -q ey-art-cluster; then \
		echo "❌ Error: ey-art-cluster not found"; \
		echo ""; \
		echo "Please create the cluster first:"; \
		echo "  k3d cluster create ey-art-cluster \\"; \
		echo "    --port \"5020:8080@loadbalancer\" \\"; \
		echo "    --port \"5432:5432@loadbalancer\" \\"; \
		echo "    --agents 2"; \
		echo ""; \
		echo "Or use: make k3d-cluster-create"; \
		exit 1; \
	fi
	@echo "✅ ey-art-cluster found"
	@echo ""
	@echo "2️⃣  Setting kubectl context to ey-art-cluster..."
	@kubectl config use-context k3d-ey-art-cluster
	@echo ""
	@echo "3️⃣  Verifying Docker image..."
	@echo "Image: $(DOCKER_IMAGE):$(DOCKER_TAG)"
	@if ! docker images $(DOCKER_IMAGE):$(DOCKER_TAG) | grep -q $(DOCKER_TAG); then \
		echo "❌ Error: Docker image $(DOCKER_IMAGE):$(DOCKER_TAG) not found"; \
		echo "Run 'make build' first"; \
		exit 1; \
	fi
	@echo "✅ Docker image found locally"
	@echo ""
	@echo "4️⃣  Loading Docker image into k3d cluster..."
	@k3d image import $(DOCKER_IMAGE):$(DOCKER_TAG) -c ey-art-cluster
	@echo ""
	@echo "5️⃣  Deploying to Kubernetes..."
	@kubectl apply -f k8/
	@echo ""
	@echo "6️⃣  Waiting for deployment to be ready..."
	@kubectl wait --for=condition=available --timeout=60s deployment/$(K8S_DEPLOYMENT_NAME) -n $(K8S_NAMESPACE) 2>/dev/null || echo "⚠️  Deployment may take a few moments to become ready"
	@echo ""
	@echo "✅ Deployed to ey-art-cluster"
	@echo ""
	@echo "📦 Docker Image Reference:"
	@echo "  docker.io/library/$(DOCKER_IMAGE):$(DOCKER_TAG)"
	@echo ""
	@echo "Check status:"
	@echo "  kubectl get pods -n $(K8S_NAMESPACE)"
	@echo "  kubectl get svc -n $(K8S_NAMESPACE)"
	@echo "  kubectl describe pod -n $(K8S_NAMESPACE) -l app=$(K8S_DEPLOYMENT_NAME)"
	@echo "  make k8s-logs"
	@echo ""
	@echo "Port forward to access locally:"
	@echo "  kubectl port-forward -n $(K8S_NAMESPACE) svc/ey-art-orchestrator-service 5020:8080"
	@echo ""
	@echo "Then visit: http://localhost:5020"

k3d-delete: k8s-delete

k3d-cluster-delete:
	@echo "⚠️  Deleting ey-art-cluster..."
	@echo ""
	@if k3d cluster list | grep -q ey-art-cluster; then \
		echo "Deleting cluster ey-art-cluster..."; \
		k3d cluster delete ey-art-cluster; \
		echo "✅ ey-art-cluster deleted"; \
	else \
		echo "✅ ey-art-cluster does not exist"; \
	fi

all: clean install test build
	@echo ""
	@echo "═══════════════════════════════════════════════════════════════════════════════"
	@echo "✅ ALL TASKS COMPLETED SUCCESSFULLY"
	@echo "═══════════════════════════════════════════════════════════════════════════════"
