"""Orchestrator for automation jobs across multiple platforms."""

import logging
from typing import List
from pathlib import Path

from app.automation.ebay_automation import EbayAutomation
from app.automation.vinted_automation import VintedAutomation
from app.automation.job_manager import JobManager

logger = logging.getLogger(__name__)


def run_automation(
    job_id: str,
    platforms: List[str],
    image_path: str,
    description: str,
    price: float,
    dry_run: bool,
    job_manager: JobManager
):
    """
    Orchestrate automation across multiple platforms.
    
    This function runs in a background task and coordinates the automation
    process for all selected platforms.
    
    Args:
        job_id: Unique job identifier
        platforms: List of platforms to post to
        image_path: Path to product image
        description: Product description
        price: Product price
        dry_run: If True, don't submit the final form
        job_manager: Job manager instance for status updates
    """
    # Set up logging for this job
    log_file = Path("storage/logs") / f"{job_id}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    )
    
    job_logger = logging.getLogger(f"job.{job_id}")
    job_logger.addHandler(file_handler)
    job_logger.setLevel(logging.INFO)
    
    job_logger.info(f"Starting automation job {job_id}")
    job_logger.info(f"Platforms: {', '.join(platforms)}")
    job_logger.info(f"Dry run: {dry_run}")
    
    # Update job status
    job_manager.update_job(job_id, status="running")
    
    # Platform automation mapping
    automation_classes = {
        "ebay": EbayAutomation,
        "vinted": VintedAutomation
    }
    
    results = {}
    overall_success = True
    
    # Run automation for each platform
    for platform in platforms:
        job_logger.info(f"Starting automation for {platform}")
        
        try:
            AutomationClass = automation_classes.get(platform)
            if not AutomationClass:
                error_msg = f"No automation available for platform: {platform}"
                job_logger.error(error_msg)
                results[platform] = {
                    "status": "error",
                    "message": error_msg
                }
                overall_success = False
                continue
            
            # Initialize automation
            automation = AutomationClass(job_logger, dry_run)
            
            # Run the automation steps
            result = automation.run(
                image_path=image_path,
                description=description,
                price=price
            )
            
            results[platform] = result
            
            if result["status"] != "success":
                overall_success = False
            
            job_logger.info(f"{platform} automation completed: {result['status']}")
            
            # Update job with platform result
            job_manager.update_platform_result(job_id, platform, result)
            
        except Exception as e:
            error_msg = f"Unexpected error during {platform} automation: {str(e)}"
            job_logger.error(error_msg, exc_info=True)
            results[platform] = {
                "status": "error",
                "message": error_msg
            }
            overall_success = False
            job_manager.update_platform_result(job_id, platform, results[platform])
    
    # Update final job status
    final_status = "completed" if overall_success else "completed_with_errors"
    job_manager.update_job(job_id, status=final_status, results=results)
    
    job_logger.info(f"Job {job_id} finished with status: {final_status}")
    
    # Clean up handler
    job_logger.removeHandler(file_handler)
    file_handler.close()
