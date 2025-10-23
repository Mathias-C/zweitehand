"""Job manager for tracking automation jobs."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from threading import Lock

logger = logging.getLogger(__name__)


class JobManager:
    """
    Manages automation job state and persistence.
    
    Jobs are stored in memory and persisted to JSON files in the logs directory.
    """
    
    def __init__(self, logs_dir: Path):
        """
        Initialize job manager.
        
        Args:
            logs_dir: Directory where job state will be persisted
        """
        self.logs_dir = logs_dir
        self.jobs: Dict[str, dict] = {}
        self.lock = Lock()
        self._load_jobs()
    
    def _load_jobs(self):
        """Load existing jobs from disk."""
        job_state_file = self.logs_dir / "jobs.json"
        if job_state_file.exists():
            try:
                with open(job_state_file, "r") as f:
                    self.jobs = json.load(f)
                logger.info(f"Loaded {len(self.jobs)} existing jobs")
            except Exception as e:
                logger.error(f"Error loading jobs: {e}")
                self.jobs = {}
    
    def _save_jobs(self):
        """Persist jobs to disk."""
        job_state_file = self.logs_dir / "jobs.json"
        try:
            with open(job_state_file, "w") as f:
                json.dump(self.jobs, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving jobs: {e}")
    
    def create_job(
        self,
        job_id: str,
        platforms: List[str],
        dry_run: bool,
        image_path: str,
        description: str,
        price: float
    ) -> dict:
        """
        Create a new job.
        
        Args:
            job_id: Unique job identifier
            platforms: List of target platforms
            dry_run: Whether this is a dry run
            image_path: Path to product image
            description: Product description
            price: Product price
            
        Returns:
            Created job data
        """
        with self.lock:
            job_data = {
                "job_id": job_id,
                "status": "created",
                "created_at": datetime.utcnow().isoformat(),
                "platforms": platforms,
                "dry_run": dry_run,
                "image_path": image_path,
                "description": description,
                "price": price,
                "results": {}
            }
            self.jobs[job_id] = job_data
            self._save_jobs()
            return job_data
    
    def update_job(self, job_id: str, **kwargs):
        """
        Update job fields.
        
        Args:
            job_id: Job to update
            **kwargs: Fields to update
        """
        with self.lock:
            if job_id in self.jobs:
                self.jobs[job_id].update(kwargs)
                self._save_jobs()
            else:
                logger.warning(f"Attempted to update non-existent job: {job_id}")
    
    def update_platform_result(self, job_id: str, platform: str, result: dict):
        """
        Update result for a specific platform.
        
        Args:
            job_id: Job ID
            platform: Platform name
            result: Result data (status, message, etc.)
        """
        with self.lock:
            if job_id in self.jobs:
                if "results" not in self.jobs[job_id]:
                    self.jobs[job_id]["results"] = {}
                self.jobs[job_id]["results"][platform] = result
                self._save_jobs()
    
    def get_job(self, job_id: str) -> Optional[dict]:
        """
        Get job data.
        
        Args:
            job_id: Job ID
            
        Returns:
            Job data or None if not found
        """
        with self.lock:
            return self.jobs.get(job_id)
    
    def list_jobs(self) -> List[dict]:
        """
        List all jobs.
        
        Returns:
            List of all job data
        """
        with self.lock:
            return list(self.jobs.values())
