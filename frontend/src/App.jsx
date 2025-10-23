import { useState } from 'react';
import UploadForm from './components/UploadForm';
import LogsView from './components/LogsView';

function App() {
  const [currentJobId, setCurrentJobId] = useState(null);
  const [showLogs, setShowLogs] = useState(false);

  const handleJobCreated = (result) => {
    setCurrentJobId(result.job_id);
    setShowLogs(true);
  };

  const handleCloseLogs = () => {
    setShowLogs(false);
    setCurrentJobId(null);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4">
      <div className="container mx-auto">
        {/* Header */}
        <header className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            Zweitehand
          </h1>
          <p className="text-gray-600">
            Automate your marketplace listings with ease
          </p>
        </header>

        {/* Main Content */}
        <div className="space-y-8">
          {!showLogs ? (
            <UploadForm onJobCreated={handleJobCreated} />
          ) : (
            <LogsView jobId={currentJobId} onClose={handleCloseLogs} />
          )}
        </div>

        {/* Footer */}
        <footer className="text-center mt-12 text-sm text-gray-500">
          <p>⚠️ Use responsibly - respect marketplace terms of service</p>
          <p className="mt-2">
            This tool automates form filling. Always verify listings before submission.
          </p>
        </footer>
      </div>
    </div>
  );
}

export default App;
