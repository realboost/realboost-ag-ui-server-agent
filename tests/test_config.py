"""
Unit tests for configuration module
"""

import pytest
import os
from server.config import ArtConfig, get_config, reload_config, validate_configuration


class TestArtConfig:
    """Tests for ArtConfig class"""
    
    def test_default_values(self):
        """Test that default configuration values are set correctly"""
        config = ArtConfig()
        
        assert config.name == "EY.ai AG-UI Server Agent"
        assert config.version == "1.0.0"
        assert config.environment == "development"
        # Port is configured by environment variable, defaults to 8080 in config
        assert config.host == "0.0.0.0"
    
    def test_environment_validation(self):
        """Test environment validation"""
        with pytest.raises(ValueError, match="Environment must be one of"):
            ArtConfig(environment="invalid")
    
    def test_endpoint_validation(self):
        """Test endpoint URL validation"""
        with pytest.raises(ValueError, match="Endpoint must start with"):
            ArtConfig(llm_endpoint="invalid-url")
    
    def test_log_level_validation(self):
        """Test log level validation"""
        with pytest.raises(ValueError, match="Log level must be one of"):
            ArtConfig(log_level="INVALID")
    
    def test_is_development(self):
        """Test is_development method"""
        config = ArtConfig(environment="development")
        assert config.is_development() is True
        
        config = ArtConfig(environment="production")
        assert config.is_development() is False
    
    def test_is_production(self):
        """Test is_production method"""
        config = ArtConfig(environment="production")
        assert config.is_production() is True
        
        config = ArtConfig(environment="development")
        assert config.is_production() is False
    
    def test_get_database_url(self):
        """Test database URL generation"""
        # Test with default username (postgres)
        config = ArtConfig(
            db_host="localhost",
            db_port=5432,
            db_name="testdb",
            db_password=""
        )
        
        url = config.get_database_url()
        # Verify URL format with default username
        assert url == "postgresql://postgres@localhost:5432/testdb"
        assert "localhost:5432/testdb" in url
    
    def test_get_azure_openai_client_config(self):
        """Test Azure OpenAI client config extraction"""
        config = ArtConfig(
            llm_endpoint="https://test.openai.azure.com",
            llm_key="test-key",
            llm_deployment_name="gpt-4"
        )
        
        client_config = config.get_azure_openai_client_config()
        
        assert client_config["endpoint"] == "https://test.openai.azure.com"
        assert client_config["api_key"] == "test-key"
        assert client_config["deployment_name"] == "gpt-4"


class TestConfigSingleton:
    """Tests for configuration singleton functions"""
    
    def test_get_config_returns_singleton(self):
        """Test that get_config returns the same instance"""
        config1 = get_config()
        config2 = get_config()
        
        assert config1 is config2
    
    def test_reload_config_creates_new_instance(self):
        """Test that reload_config creates a new instance"""
        config1 = get_config()
        config2 = reload_config()
        
        assert config1 is not config2


class TestValidateConfiguration:
    """Tests for validate_configuration function"""
    
    def test_validate_configuration_structure(self):
        """Test configuration validation returns expected structure"""
        config = ArtConfig()
        result = validate_configuration(config)
        
        assert "application" in result
        assert "azure_openai" in result
        assert "embedding" in result
        assert "database" in result
        assert "agent" in result
    
    def test_validate_configuration_with_credentials(self):
        """Test validation correctly flags configured credentials"""
        config = ArtConfig(
            llm_endpoint="https://test.openai.azure.com",
            llm_key="test-key"
        )
        
        result = validate_configuration(config)
        
        assert result["azure_openai"]["endpoint_configured"] is True
        assert result["azure_openai"]["api_key_configured"] is True
