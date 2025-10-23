import { useState, useEffect } from 'react';
import { getJobStatus } from '../ApiClient';

/**
 * Component to display job logs and status.
 */
export default function LogsView({ jobId, onClose }) {
  const [jobData, setJobData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    if (!jobId) return;

    const fetchJobStatus = async () => {
      try {
        const data = await getJobStatus(jobId);
        setJobData(data);
        setError(null);

        // Stop auto-refresh if job is completed
        if (data.status === 'completed' || data.status === 'completed_with_errors') {
          setAutoRefresh(false);
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchJobStatus();

    // Auto-refresh every 3 seconds if job is running
    let interval;
    if (autoRefresh) {
      interval = setInterval(fetchJobStatus, 3000);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [jobId, autoRefresh]);

  if (!jobId) return null;

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6 max-w-4xl mx-auto">
        <div className="flex items-center justify-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow-md p-6 max-w-4xl mx-auto">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800">{error}</p>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="mt-4 px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700"
          >
            Close
          </button>
        )}
      </div>
    );
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800';
      case 'running':
      case 'started':
        return 'bg-blue-100 text-blue-800';
      case 'completed_with_errors':
        return 'bg-yellow-100 text-yellow-800';
      case 'error':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">Job Status</h2>
          <p className="text-sm text-gray-500 font-mono">{jobId}</p>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700"
          >
            Close
          </button>
        )}
      </div>

      {/* Status Badge */}
      <div className="mb-6">
        <span className={`px-3 py-1 rounded-full text-sm font-semibold ${getStatusColor(jobData.status)}`}>
          {jobData.status.replace('_', ' ').toUpperCase()}
        </span>
        {jobData.dry_run && (
          <span className="ml-2 px-3 py-1 rounded-full text-sm font-semibold bg-yellow-100 text-yellow-800">
            DRY RUN
          </span>
        )}
      </div>

      {/* Job Info */}
      <div className="mb-6 grid grid-cols-2 gap-4">
        <div>
          <p className="text-sm text-gray-500">Created At</p>
          <p className="font-medium">{new Date(jobData.created_at).toLocaleString()}</p>
        </div>
        <div>
          <p className="text-sm text-gray-500">Platforms</p>
          <p className="font-medium">{jobData.platforms.join(', ')}</p>
        </div>
      </div>

      {/* Platform Results */}
      {jobData.results && Object.keys(jobData.results).length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3">Platform Results</h3>
          <div className="space-y-3">
            {Object.entries(jobData.results).map(([platform, result]) => (
              <div
                key={platform}
                className={`p-4 rounded-lg border ${
                  result.status === 'success'
                    ? 'bg-green-50 border-green-200'
                    : 'bg-red-50 border-red-200'
                }`}
              >
                <div className="flex justify-between items-center">
                  <span className="font-semibold capitalize">{platform}</span>
                  <span className={`px-2 py-1 rounded text-xs font-semibold ${
                    result.status === 'success'
                      ? 'bg-green-200 text-green-800'
                      : 'bg-red-200 text-red-800'
                  }`}>
                    {result.status}
                  </span>
                </div>
                <p className="text-sm mt-2">{result.message}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Logs */}
      <div>
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-lg font-semibold">Logs</h3>
          <label className="flex items-center text-sm">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="mr-2"
            />
            Auto-refresh
          </label>
        </div>
        
        <div className="bg-gray-900 text-green-400 p-4 rounded-lg font-mono text-xs overflow-x-auto max-h-96 overflow-y-auto">
          {jobData.logs && jobData.logs.length > 0 ? (
            jobData.logs.map((log, index) => (
              <div key={index} className="whitespace-pre-wrap break-all">
                {log}
              </div>
            ))
          ) : (
            <div className="text-gray-500">No logs available</div>
          )}
        </div>
      </div>
    </div>
  );
}
