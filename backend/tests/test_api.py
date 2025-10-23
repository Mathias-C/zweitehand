"""
Test suite for Zweitehand backend API.

Run tests with: pytest
"""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns correct service info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Zweitehand Marketplace Automation"
    assert data["version"] == "1.0.0"
    assert data["status"] == "running"


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "automation_mode" in data
    assert "storage_ready" in data


def test_create_listing_missing_fields():
    """Test that creating a listing without required fields fails."""
    response = client.post("/api/listings", data={})
    assert response.status_code == 422  # Validation error


def test_create_listing_invalid_platform():
    """Test that invalid platform names are rejected."""
    # Create a dummy image file
    files = {"image": ("test.jpg", b"fake image content", "image/jpeg")}
    data = {
        "description": "Test product description that is long enough",
        "price": "10.00",
        "platforms": "invalid_platform",
        "dry_run": "true"
    }
    
    response = client.post("/api/listings", files=files, data=data)
    assert response.status_code == 400
    assert "Unsupported platforms" in response.json()["detail"]


def test_create_listing_no_platforms():
    """Test that at least one platform must be specified."""
    files = {"image": ("test.jpg", b"fake image content", "image/jpeg")}
    data = {
        "description": "Test product description that is long enough",
        "price": "10.00",
        "platforms": "",
        "dry_run": "true"
    }
    
    response = client.post("/api/listings", files=files, data=data)
    assert response.status_code == 400


def test_create_listing_invalid_image():
    """Test that non-image files are rejected."""
    files = {"image": ("test.txt", b"not an image", "text/plain")}
    data = {
        "description": "Test product description that is long enough",
        "price": "10.00",
        "platforms": "ebay",
        "dry_run": "true"
    }
    
    response = client.post("/api/listings", files=files, data=data)
    assert response.status_code == 400
    assert "Invalid image type" in response.json()["detail"]


def test_get_nonexistent_job():
    """Test that getting a non-existent job returns 404."""
    response = client.get("/api/jobs/nonexistent-job-id")
    assert response.status_code == 404


def test_list_jobs():
    """Test listing all jobs."""
    response = client.get("/api/jobs")
    assert response.status_code == 200
    data = response.json()
    assert "jobs" in data
    assert isinstance(data["jobs"], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
