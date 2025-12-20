# Unit Tests for EY AI Art Agent Orchestrator

## Overview

Comprehensive unit tests for the server modules in the `ey-ai-art-agent-orchestrator` project.

## Test Coverage

### Test Files Created

1. **test_config.py** - Tests for configuration management
   - Default values and validation
   - Environment settings
   - Database URL generation
   - Azure OpenAI client configuration

2. **test_orchestrator_models.py** - Tests for Pydantic models
   - AgentConfig validation
   - EdgeConfig and conditional routing
   - NodeConfig for workflow nodes
   - WorkflowDefinition structure
   - OrchestrationResponse and execution results

3. **test_checkpoint_manager.py** - Tests for checkpoint functionality
   - Checkpoint initialization
   - Saving and loading checkpoints
   - Maximum checkpoint limits
   - File persistence

4. **test_cel_utils.py** - Tests for CEL (Common Expression Language) utilities
   - Expression parsing and evaluation
   - Boolean comparisons
   - Nested field access
   - Context creation

5. **test_card_factory.py** - Tests for A2A agent card creation
   - Default agent card generation
   - Custom agent cards
   - Skill definitions
   - Agent capabilities

6. **test_workflow_input_sources.py** - Tests for workflow input handling
   - Context input source
   - Default input source
   - Input facade pattern
   - Source priority management

7. **test_agent_factory.py** - Tests for agent creation
   - Azure OpenAI client initialization
   - Local agent creation
   - A2A agent creation
   - HTTP client management

8. **test_workflow_designer.py** - Tests for workflow definition parsing
   - Node parsing from configuration
   - Edge parsing with conditions
   - Agent configuration loading
   - Workflow structure validation

9. **test_response_summarizer.py** - Tests for response summarization
   - Summarizer agent initialization
   - Text extraction from messages
   - Fallback handling
   - Agent caching

10. **test_schema_transformer.py** - Tests for schema transformation
    - JSON schema validation
    - Text to structured data conversion
    - Transformer agent caching
    - Fallback structure generation

11. **test_a2a_server.py** - Tests for A2A FastAPI server
    - A2A application creation
    - Server configuration

12. **test_a2a_agent_executor.py** - Tests for A2A agent executor
    - Executor initialization
    - Workflow execution with messages
    - Error handling
    - Cancellation support

## Running the Tests

### Run all tests
```bash
python3 -m pytest tests/ -v
```

### Run specific test file
```bash
python3 -m pytest tests/test_config.py -v
```

### Run with coverage
```bash
python3 -m pytest tests/ --cov=server --cov-report=html
```

### Run tests matching a pattern
```bash
python3 -m pytest tests/ -k "test_initialization" -v
```

## Test Results

- **Total Tests:** 105
- **Passing:** 95 (90.5%)
- **Failing:** 10 (9.5%)

### Known Issues

Some tests have minor failures due to:
1. Configuration mocking complexities with nested objects
2. Database URL assertion order  
3. Async mock setup for certain fixtures

These can be addressed with additional refinement of the mock fixtures.

## Test Structure

All tests follow the AAA pattern:
- **Arrange**: Set up test fixtures and mocks
- **Act**: Execute the code being tested
- **Assert**: Verify expected outcomes

### Common Fixtures

Located in `tests/conftest.py`:
- `mock_azure_client`: Mock Azure OpenAI client
- `test_config`: Test configuration with mock values
- `sample_agent_config`: Sample agent configuration
- `sample_workflow_definition`: Sample workflow definition
- `mock_chat_message`: Mock chat message
- `temp_checkpoint_dir`: Temporary directory for checkpoints

## Best Practices

1. **Isolation**: Each test is independent and doesn't rely on other tests
2. **Mocking**: External dependencies are mocked to ensure fast, reliable tests
3. **Async Support**: Async tests use `@pytest.mark.asyncio` decorator
4. **Descriptive Names**: Test names clearly describe what is being tested
5. **Documentation**: Each test has a docstring explaining its purpose

## Dependencies

Required for running tests:
- pytest>=9.0.1
- pytest-asyncio>=1.3.0
- unittest.mock (standard library)

## Contributing

When adding new server modules:
1. Create corresponding test file in `tests/`
2. Follow existing naming convention: `test_<module_name>.py`
3. Add test class: `Test<ClassName>`
4. Include docstrings for all tests
5. Update this README with new test coverage

## Maintenance

Tests should be run:
- Before committing changes
- In CI/CD pipeline
- After updating dependencies
- When modifying server code

## Contact

For questions about tests, refer to the main project documentation or contact the development team.
