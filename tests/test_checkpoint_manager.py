"""
Unit tests for checkpoint manager
"""

import pytest
import json
import time
from pathlib import Path
from unittest.mock import Mock, patch
from server.checkpoint_manager import CheckpointManager


@pytest.fixture
def mock_config_for_checkpoint():
    """Mock configuration for checkpoint manager"""
    with patch('server.checkpoint_manager.get_config') as mock_get_config:
        mock_config = Mock()
        mock_config.orchestrator_checkpoint_storage_path = "/tmp/checkpoints"
        mock_config.orchestrator_checkpoint_interval = 10
        mock_get_config.return_value = mock_config
        yield mock_config


class TestCheckpointManager:
    """Tests for CheckpointManager class"""
    
    @pytest.mark.asyncio
    async def test_initialization(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test checkpoint manager initialization"""
        manager = CheckpointManager(
            storage_path=temp_checkpoint_dir,
            save_interval=10,
            max_checkpoints=5
        )
        
        assert manager.storage_path == Path(temp_checkpoint_dir)
        assert manager.save_interval == 10
        assert manager.max_checkpoints == 5
        assert len(manager.checkpoints) == 0
    
    @pytest.mark.asyncio
    async def test_save_checkpoint(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test saving a checkpoint"""
        manager = CheckpointManager(storage_path=temp_checkpoint_dir)
        
        checkpoint_data = {
            "workflow_id": "test-123",
            "step": 1,
            "data": {"test": "value"}
        }
        
        await manager.save_checkpoint(checkpoint_data)
        
        assert len(manager.checkpoints) == 1
        assert manager.checkpoints[0]["data"] == checkpoint_data
    
    @pytest.mark.asyncio
    async def test_checkpoint_file_created(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test that checkpoint file is created on disk"""
        manager = CheckpointManager(storage_path=temp_checkpoint_dir)
        
        checkpoint_data = {"test": "data"}
        await manager.save_checkpoint(checkpoint_data)
        
        checkpoint_files = list(Path(temp_checkpoint_dir).glob("*.json"))
        assert len(checkpoint_files) == 1
    
    @pytest.mark.asyncio
    async def test_load_checkpoint(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test loading a saved checkpoint"""
        manager = CheckpointManager(storage_path=temp_checkpoint_dir)
        
        checkpoint_data = {"workflow_id": "test-456", "step": 2}
        await manager.save_checkpoint(checkpoint_data)
        
        checkpoint_id = manager.checkpoints[0]["checkpoint_id"]
        loaded = await manager.load_checkpoint(checkpoint_id)
        
        assert loaded is not None
        assert loaded["data"] == checkpoint_data
    
    @pytest.mark.asyncio
    async def test_max_checkpoints_limit(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test that old checkpoints are deleted when max is exceeded"""
        manager = CheckpointManager(
            storage_path=temp_checkpoint_dir,
            max_checkpoints=3
        )
        
        for i in range(5):
            await manager.save_checkpoint({"step": i})
            time.sleep(0.01)
        
        assert len(manager.checkpoints) == 3
        
        checkpoint_files = list(Path(temp_checkpoint_dir).glob("*.json"))
        assert len(checkpoint_files) == 3
    
    @pytest.mark.asyncio
    async def test_list_checkpoints(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test listing available checkpoints"""
        manager = CheckpointManager(storage_path=temp_checkpoint_dir)
        
        for i in range(3):
            await manager.save_checkpoint({"step": i})
            time.sleep(0.01)
        
        checkpoint_ids = manager.list_checkpoints()
        assert len(checkpoint_ids) == 3
    
    @pytest.mark.asyncio
    async def test_load_nonexistent_checkpoint(self, temp_checkpoint_dir, mock_config_for_checkpoint):
        """Test loading a checkpoint that doesn't exist"""
        manager = CheckpointManager(storage_path=temp_checkpoint_dir)
        
        loaded = await manager.load_checkpoint("nonexistent_id")
        assert loaded is None
