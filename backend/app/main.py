"""
FastAPI backend for Zweitehand marketplace automation.

This backend accepts listing uploads (image, description, price, platforms)
and orchestrates browser automation to publish to eBay Kleinanzeigen and Vinted.
"""

import os
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.automation.job_manager import JobManager
from app.automation.orchestrator import run_automation

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Storage paths
STORAGE_BASE = Path("storage")
IMAGES_DIR = STORAGE_BASE / "images"
LOGS_DIR = STORAGE_BASE / "logs"

# Ensure storage directories exist
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Job manager for tracking automation jobs
job_manager = JobManager(LOGS_DIR)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app."""
    logger.info("Starting Zweitehand backend...")
    yield
    logger.info("Shutting down Zweitehand backend...")


app = FastAPI(
    title="Zweitehand Marketplace Automation",
    description="Automate listing publication to second-hand marketplaces",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class ListingRequest(BaseModel):
    """Listing submission request model."""
    description: str = Field(..., min_length=10, max_length=5000)
    price: float = Field(..., gt=0)
    platforms: List[str] = Field(..., min_items=1)
    dry_run: bool = Field(default=False)


class JobResponse(BaseModel):
    """Job creation response."""
    job_id: str
    status: str
    message: str


class JobStatus(BaseModel):
    """Job status response."""
    job_id: str
    status: str
    created_at: str
    platforms: List[str]
    dry_run: bool
    logs: List[str]
    results: dict


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Zweitehand Marketplace Automation",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint.
    
    Returns service health status and configuration info.
    """
    automation_mode = os.getenv("AUTOMATION_MODE", "host")
    chromedriver_path = os.getenv("CHROMEDRIVER_PATH", "chromedriver")
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "automation_mode": automation_mode,
        "chromedriver_configured": bool(chromedriver_path),
        "storage_ready": IMAGES_DIR.exists() and LOGS_DIR.exists()
    }


@app.post("/api/listings", response_model=JobResponse)
async def create_listing(
    background_tasks: BackgroundTasks,
    image: UploadFile = File(...),
    description: str = Form(...),
    price: float = Form(...),
    platforms: str = Form(...),  # Comma-separated platform names
    dry_run: bool = Form(False)
):
    """
    Create a new marketplace listing.
    
    Accepts an image file, description, price, and target platforms.
    Starts a background automation job and returns a job ID for tracking.
    
    Args:
        image: Product image file
        description: Product description (10-5000 chars)
        price: Product price (must be > 0)
        platforms: Comma-separated platform names (e.g., "ebay,vinted")
        dry_run: If True, navigate and fill forms but don't submit
        
    Returns:
        JobResponse with job_id and initial status
    """
    try:
        # Validate platforms
        platform_list = [p.strip().lower() for p in platforms.split(",") if p.strip()]
        supported_platforms = {"ebay", "vinted"}
        invalid_platforms = set(platform_list) - supported_platforms
        
        if invalid_platforms:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported platforms: {', '.join(invalid_platforms)}. "
                       f"Supported: {', '.join(supported_platforms)}"
            )
        
        if not platform_list:
            raise HTTPException(
                status_code=400,
                detail="At least one platform must be specified"
            )
        
        # Validate image
        if not image.content_type or not image.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid image type: {image.content_type}"
            )
        
        # Generate job ID
        job_id = str(uuid.uuid4())
        
        # Save image to storage
        image_filename = f"{job_id}_{image.filename}"
        image_path = IMAGES_DIR / image_filename
        
        with open(image_path, "wb") as f:
            content = await image.read()
            f.write(content)
        
        logger.info(f"Created job {job_id} for platforms: {platform_list}, dry_run={dry_run}")
        
        # Create job in job manager
        job_manager.create_job(
            job_id=job_id,
            platforms=platform_list,
            dry_run=dry_run,
            image_path=str(image_path),
            description=description,
            price=price
        )
        
        # Start automation in background
        background_tasks.add_task(
            run_automation,
            job_id=job_id,
            platforms=platform_list,
            image_path=str(image_path),
            description=description,
            price=price,
            dry_run=dry_run,
            job_manager=job_manager
        )
        
        return JobResponse(
            job_id=job_id,
            status="started",
            message=f"Automation job started for {', '.join(platform_list)}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating listing: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """
    Get status and logs for a specific job.
    
    Args:
        job_id: UUID of the job
        
    Returns:
        JobStatus with current status, logs, and results
    """
    job_data = job_manager.get_job(job_id)
    
    if not job_data:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    # Read logs
    log_file = LOGS_DIR / f"{job_id}.log"
    logs = []
    if log_file.exists():
        with open(log_file, "r") as f:
            logs = f.readlines()
    
    return JobStatus(
        job_id=job_id,
        status=job_data["status"],
        created_at=job_data["created_at"],
        platforms=job_data["platforms"],
        dry_run=job_data["dry_run"],
        logs=logs,
        results=job_data.get("results", {})
    )


@app.get("/api/jobs")
async def list_jobs():
    """
    List all jobs.
    
    Returns:
        List of all jobs with their current status
    """
    jobs = job_manager.list_jobs()
    return {"jobs": jobs}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BACKEND_PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
