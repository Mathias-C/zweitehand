/**
 * API client for Zweitehand backend communication.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Create a new listing.
 * 
 * @param {File} image - Product image file
 * @param {string} description - Product description
 * @param {number} price - Product price
 * @param {string[]} platforms - Array of platform names
 * @param {boolean} dryRun - Whether to run in dry-run mode
 * @returns {Promise<Object>} Job response with job_id
 */
export async function createListing(image, description, price, platforms, dryRun) {
  const formData = new FormData();
  formData.append('image', image);
  formData.append('description', description);
  formData.append('price', price.toString());
  formData.append('platforms', platforms.join(','));
  formData.append('dry_run', dryRun.toString());

  const response = await fetch(`${API_BASE_URL}/api/listings`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to create listing');
  }

  return response.json();
}

/**
 * Get job status and logs.
 * 
 * @param {string} jobId - Job ID
 * @returns {Promise<Object>} Job status with logs and results
 */
export async function getJobStatus(jobId) {
  const response = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to fetch job status');
  }

  return response.json();
}

/**
 * List all jobs.
 * 
 * @returns {Promise<Object>} List of all jobs
 */
export async function listJobs() {
  const response = await fetch(`${API_BASE_URL}/api/jobs`);

  if (!response.ok) {
    throw new Error('Failed to fetch jobs');
  }

  return response.json();
}

/**
 * Check backend health.
 * 
 * @returns {Promise<Object>} Health status
 */
export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);

  if (!response.ok) {
    throw new Error('Backend health check failed');
  }

  return response.json();
}
