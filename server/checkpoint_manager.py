# checkpoint_manager.py
"""
Checkpoint Manager for workflow state persistence.
Manages workflow checkpoints for state recovery and debugging.
"""

import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

from .config import get_config

# Initialize configuration and logger
config = get_config()
logger = logging.getLogger(__name__)


class CheckpointManager:
    """Manages workflow checkpoints for state persistence"""
    
    def __init__(self, storage_path: Optional[str] = None, save_interval: Optional[int] = None, max_checkpoints: Optional[int] = None):
        # Use config defaults if not provided
        self.storage_path = Path(storage_path or config.orchestrator_checkpoint_storage_path)
        self.save_interval = save_interval or config.orchestrator_checkpoint_interval
        self.max_checkpoints = max_checkpoints or 5
        self.checkpoints: List[Dict[str, Any]] = []
        self._checkpoint_counter = 0
        
        # Create storage directory if it doesn't exist
        self.storage_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"CheckpointManager initialized - Storage: {self.storage_path}, Interval: {self.save_interval}s")
    
    async def save_checkpoint(self, checkpoint_data: Dict[str, Any]):
        """Save a checkpoint to persistent storage"""
        timestamp = time.time()
        self._checkpoint_counter += 1
        checkpoint = {
            "timestamp": timestamp,
            "data": checkpoint_data,
            "checkpoint_id": f"cp_{int(timestamp)}_{self._checkpoint_counter}"
        }
        
        # Add to in-memory list
        self.checkpoints.append(checkpoint)
        
        # Save to file
        checkpoint_file = self.storage_path / f"{checkpoint['checkpoint_id']}.json"
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        
        # Maintain max checkpoints limit
        if len(self.checkpoints) > self.max_checkpoints:
            old_checkpoint = self.checkpoints.pop(0)
            old_file = self.storage_path / f"{old_checkpoint['checkpoint_id']}.json"
            if old_file.exists():
                old_file.unlink()
        
        print(f"💾 Checkpoint saved: {checkpoint['checkpoint_id']}")
    
    async def load_checkpoint(self, checkpoint_id: str) -> Optional[Dict[str, Any]]:
        """Load a specific checkpoint"""
        checkpoint_file = self.storage_path / f"{checkpoint_id}.json"
        if checkpoint_file.exists():
            with open(checkpoint_file, 'r') as f:
                return json.load(f)
        return None
    
    def list_checkpoints(self) -> List[str]:
        """List all available checkpoints"""
        return [cp['checkpoint_id'] for cp in self.checkpoints]