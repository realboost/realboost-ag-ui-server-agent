"""
Configuration management for Dynamic Orchestrator
Centralized configuration using Pydantic Settings with environment variable support
"""
 
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import logging
 
# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent


class ArtConfig(BaseSettings):
    """Unified ART Orchestrator Configuration"""
    
    # Application settings
    name: str = Field(default="EY.ai AG-UI Server Agent", description="Application name")
    version: str = Field(default="1.0.0", description="Application version")
    description: str = Field(default="EY.ai AG-UI Server Agent with A2A Protocol and AG-UI streaming support", description="Application description")
    environment: str = Field(default="development", description="Application environment")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Server settings
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8080, description="Server port (container internal)")
    reload: bool = Field(default=True, description="Auto-reload on changes")
    workers: int = Field(default=1, description="Number of worker processes")
    
    # Database settings (supports DB_ and PG_ prefixes)
    db_host: str = Field(default="localhost", description="Database host", alias="PG_HOST")
    db_port: int = Field(default=5432, description="Database port", alias="PG_PORT")
    db_name: str = Field(default="orchestrator", description="Database name")
    db_username: str = Field(default="postgres", description="Database username", alias="PG_USER")
    db_password: str = Field(default="", description="Database password", alias="PG_PASSWORD")
    db_platform_db: str = Field(default="art-context", description="Platform database name")
    
    # Azure OpenAI / LLM settings
    llm_endpoint: str = Field(default="", description="Azure OpenAI endpoint URL")
    llm_key: str = Field(default="", description="Azure OpenAI API key")
    llm_version: str = Field(default="2024-02-01", description="Azure OpenAI API version")
    llm_deployment_name: str = Field(default="gpt-4o", description="Azure OpenAI deployment name")
    llm_model: str = Field(default="gpt-4", description="Azure OpenAI model name")
    llm_max_tokens: int = Field(default=4000, description="Maximum tokens for responses")
    llm_temperature: float = Field(default=0.7, description="Temperature for response generation")
    llm_system_prompt: str = Field(default="", description="System prompt for LLM")
    
    # Embedding settings
    embed_provider: str = Field(default="azure", description="Embedding provider")
    embed_base_url: str = Field(default="", description="Embedding base URL")
    embed_model: str = Field(default="text-embedding-ada-002", description="Embedding model")
    embed_deployment_name: str = Field(default="text-embedding-ada-002", description="Embedding deployment name")
    embed_api_key: str = Field(default="", description="Embedding API key")
    embed_api_version: str = Field(default="v1", description="Embedding API version")
    
    # Agent settings
    agent_id: str = Field(default="agent1", description="Agent ID")
    agent_name: str = Field(default="Assistant", description="Agent name")
    agent_description: str = Field(default="AI Assistant", description="Agent description")
    
    # Orchestrator settings
    orchestrator_max_concurrent_workflows: int = Field(default=10, description="Maximum concurrent workflows")
    orchestrator_default_timeout: int = Field(default=300, description="Default workflow timeout in seconds")
    orchestrator_checkpoint_enabled: bool = Field(default=True, description="Enable checkpoint functionality")
    orchestrator_checkpoint_interval: int = Field(default=10, description="Checkpoint save interval")
    orchestrator_checkpoint_storage_path: str = Field(default="./workflow_checkpoints", description="Checkpoint storage path")
    orchestrator_event_logging_enabled: bool = Field(default=True, description="Enable event logging")
    
    # A2A settings
    a2a_enabled: bool = Field(default=True, description="Enable A2A communication")
    a2a_timeout: int = Field(default=30, description="A2A request timeout in seconds")
    a2a_retry_attempts: int = Field(default=3, description="Number of retry attempts")
    a2a_retry_delay: float = Field(default=1.0, description="Delay between retries in seconds")
    
    # Workflow settings
    workflow_nodes: str = Field(default="[]", description="JSON array of workflow nodes", validation_alias="WORKFLOW_NODES")
    workflow_edges: str = Field(default="[]", description="JSON array of workflow edges", validation_alias="WORKFLOW_EDGES")
    workflow_agent_list: str = Field(default="[]", description="JSON array of agent configurations", validation_alias="AGENT_LIST")
    
    # Summarizer settings
    summarizer_system_prompt_template: str = Field(
        default="""You are a specialized summarizer agent. Your role is to take multiple agent responses from a workflow and create a comprehensive, well-structured summary.

Guidelines:
1. Combine all agent responses into a coherent, unified response
2. Preserve important details like numbers, calculations, dates, and specific recommendations
3. Organize the information logically with clear sections
4. Remove redundancy while maintaining completeness
5. Format the output to be easily readable
6. If there are conflicting information between agents, note the discrepancies
7. Maintain the professional tone and accuracy of the original responses

Input will be multiple agent responses separated by markers. Output should be a single, comprehensive response that incorporates all the valuable information from each agent.""",
        description="System prompt template for summarizer agent"
    )
    summarizer_agent_description: str = Field(
        default="Specialized agent for summarizing multiple agent responses",
        description="Description of the summarizer agent"
    )
    
    # Security settings
    security_secret_key: str = Field(default="your-secret-key-change-in-production", description="Application secret key")
    security_algorithm: str = Field(default="HS256", description="JWT algorithm")
    security_access_token_expire_minutes: int = Field(default=30, description="Access token expiration in minutes")
    security_allowed_hosts: List[str] = Field(default=["*"], description="Allowed hosts for CORS")
    
    # Logging settings
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="%(asctime)s - %(name)s - %(levelname)s - %(message)s", description="Log format")
    log_file_enabled: bool = Field(default=False, description="Enable file logging")
    log_file_path: str = Field(default="orchestrator.log", description="Log file path")
    log_console_enabled: bool = Field(default=True, description="Enable console logging")
    log_max_file_size: int = Field(default=10485760, description="Max log file size in bytes (10MB)")
    log_backup_count: int = Field(default=5, description="Number of backup log files")
    
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @field_validator('environment')
    @classmethod
    def validate_environment(cls, v: str) -> str:
        valid_envs = ['development', 'staging', 'production', 'test']
        if v.lower() not in valid_envs:
            raise ValueError(f'Environment must be one of: {valid_envs}')
        return v.lower()
    
    @field_validator('llm_endpoint')
    @classmethod
    def validate_endpoint(cls, v: str) -> str:
        if v and not v.startswith(('http://', 'https://')):
            raise ValueError('Endpoint must start with http:// or https://')
        return v
    
    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level must be one of: {valid_levels}')
        return v.upper()
    
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.environment == "development"
    
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.environment == "production"
    
    def get_database_url(self) -> str:
        """Get database connection URL"""
        if self.db_password:
            return f"postgresql://{self.db_username}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        return f"postgresql://{self.db_username}@{self.db_host}:{self.db_port}/{self.db_name}"
    
    def get_agent_metadata(self, agent_name: str) -> Optional[str]:
        """
        Get agent metadata/schema from environment variables.
        Tries multiple variations of the agent name.
        
        Args:
            agent_name: Name of the agent (e.g., "processing-agent")
            
        Returns:
            JSON string of agent metadata if found, None otherwise
        """
        # Try different variations of the agent name
        variations = [
            f"{agent_name}-meta",  # e.g., processing-agent-meta
            f"{agent_name.replace('-agent', '')}-meta",  # e.g., processing-meta
            f"{agent_name.replace('-', '_')}-meta",  # e.g., processing_agent_meta
        ]
        
        env_vars = os.environ
        for key in variations:
            value = env_vars.get(key)
            if value:
                return value
        
        return None
    
    def get_all_env_vars(self) -> Dict[str, str]:
        """Get all environment variables for agent metadata lookup"""
        return dict(os.environ)
    
    def get_azure_openai_client_config(self) -> Dict[str, Any]:
        """
        Get Azure OpenAI client configuration as a dictionary.
        
        Returns:
            Dictionary with Azure OpenAI client configuration
        """
        return {
            "endpoint": self.llm_endpoint,  # Changed from azure_endpoint to endpoint
            "api_key": self.llm_key,
            "api_version": self.llm_version,
            "deployment_name": self.llm_deployment_name,
            "model": self.llm_model,
            "max_tokens": self.llm_max_tokens,
            "temperature": self.llm_temperature
        }
 
 
# Global configuration instance
_config: Optional[ArtConfig] = None
 
 
def get_config() -> ArtConfig:
    """Get the global configuration instance"""
    global _config
    if _config is None:
        _config = ArtConfig()
    return _config
 
 
def reload_config() -> ArtConfig:
    """Reload configuration from environment/files"""
    global _config
    _config = ArtConfig()
    return _config
 
 
def validate_configuration(config: Optional[ArtConfig] = None) -> Dict[str, Any]:
    """Validate and return configuration summary"""
    if config is None:
        config = get_config()
    
    return {
        "application": {
            "name": config.name,
            "version": config.version,
            "environment": config.environment,
            "debug": config.debug
        },
        "azure_openai": {
            "endpoint_configured": bool(config.llm_endpoint),
            "api_key_configured": bool(config.llm_key),
            "deployment": config.llm_deployment_name,
            "api_version": config.llm_version,
            "max_tokens": config.llm_max_tokens,
            "temperature": config.llm_temperature
        },
        "embedding": {
            "provider": config.embed_provider,
            "base_url_configured": bool(config.embed_base_url),
            "model": config.embed_model,
            "api_key_configured": bool(config.embed_api_key)
        },
        "database": {
            "host": config.db_host,
            "port": config.db_port,
            "username": config.db_username,
            "password_configured": bool(config.db_password),
            "platform_db": config.db_platform_db
        },
        "agent": {
            "id": config.agent_id,
            "name": config.agent_name,
            "description": config.agent_description
        },
        "orchestrator": {
            "max_concurrent_workflows": config.orchestrator_max_concurrent_workflows,
            "checkpoint_enabled": config.orchestrator_checkpoint_enabled,
            "default_timeout": config.orchestrator_default_timeout
        },
        "summarizer": {
            "agent_description": config.summarizer_agent_description,
            "system_prompt_configured": bool(config.summarizer_system_prompt_template.strip())
        },
        "workflow": {
            "nodes_configured": config.workflow_nodes != "[]",
            "edges_configured": config.workflow_edges != "[]",
            "agents_configured": config.workflow_agent_list != "[]"
        }
    }
 
 
def configure_logging(config: Optional[ArtConfig] = None) -> None:
    """Configure logging based on settings"""
    if config is None:
        config = get_config()
    
    # Create handlers
    handlers = []
    
    if config.log_console_enabled:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(config.log_format))
        handlers.append(console_handler)
    
    if config.log_file_enabled:
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            config.log_file_path,
            maxBytes=config.log_max_file_size,
            backupCount=config.log_backup_count
        )
        file_handler.setFormatter(logging.Formatter(config.log_format))
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format=config.log_format,
        handlers=handlers,
        force=True
    )
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {config.log_level}, File: {config.log_file_enabled}, Console: {config.log_console_enabled}")
    
    # Log configuration summary
    validation_result = validate_configuration(config)
    logger.info("Configuration validation completed:")
    logger.info(f"  - Azure OpenAI: {'✅' if validation_result['azure_openai']['endpoint_configured'] else '❌'}")
    logger.info(f"  - Embedding: {'✅' if validation_result['embedding']['base_url_configured'] else '❌'}")
    logger.info(f"  - Database: {'✅' if validation_result['database']['password_configured'] else '❌'}")
    logger.info(f"  - Agent ID: {validation_result['agent']['id']}")
    logger.info(f"  - Summarizer: {'✅' if validation_result['summarizer']['system_prompt_configured'] else '❌'}")
    logger.info(f"  - Environment: {validation_result['application']['environment']}")
 
 
# Initialize configuration and logging on module import
config = get_config()
configure_logging(config)