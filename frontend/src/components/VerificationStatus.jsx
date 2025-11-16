import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { kycAPI } from '../api';
import { Loader, CheckCircle, XCircle, AlertCircle, ArrowLeft } from 'lucide-react';

export default function VerificationStatus() {
  const { kycId } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState(null);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const statusResponse = await kycAPI.getStatus(kycId);
        setStatus(statusResponse.data);

        // If completed, fetch full report
        if (['APPROVED', 'REJECTED', 'MANUAL_REVIEW'].includes(statusResponse.data.status)) {
          const reportResponse = await kycAPI.getReport(kycId);
          setReport(reportResponse.data);
        }
        
        setLoading(false);
      } catch (err) {
        setError('Failed to fetch verification status');
        setLoading(false);
      }
    };

    fetchStatus();

    // Poll for updates every 5 seconds if still processing
    const interval = setInterval(() => {
      if (status && !['APPROVED', 'REJECTED', 'MANUAL_REVIEW'].includes(status.status)) {
        fetchStatus();
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [kycId, status?.status]);

  const getStatusIcon = () => {
    if (!status) return null;
    
    switch (status.status) {
      case 'APPROVED':
        return <CheckCircle className="h-16 w-16 text-green-500" />;
      case 'REJECTED':
        return <XCircle className="h-16 w-16 text-red-500" />;
      case 'MANUAL_REVIEW':
        return <AlertCircle className="h-16 w-16 text-yellow-500" />;
      default:
        return <Loader className="h-16 w-16 text-indigo-500 animate-spin" />;
    }
  };

  const getStatusMessage = () => {
    if (!status) return '';
    
    switch (status.status) {
      case 'APPROVED':
        return 'Your KYC verification has been approved!';
      case 'REJECTED':
        return 'Your KYC verification was rejected.';
      case 'MANUAL_REVIEW':
        return 'Your application is under manual review.';
      case 'IN_PROGRESS':
        return 'Verification in progress...';
      default:
        return 'Processing your documents...';
    }
  };

  const getRiskCategoryColor = (category) => {
    switch (category) {
      case 'LOW':
        return 'text-green-600 bg-green-50';
      case 'MEDIUM':
        return 'text-yellow-600 bg-yellow-50';
      case 'HIGH':
        return 'text-red-600 bg-red-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader className="h-12 w-12 text-indigo-500 animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <XCircle className="h-16 w-16 text-red-500 mx-auto mb-4" />
          <p className="text-xl text-gray-700">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center text-gray-700 hover:text-gray-900"
          >
            <ArrowLeft className="h-5 w-5 mr-2" />
            Back to Dashboard
          </button>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Status Card */}
        <div className="bg-white rounded-lg shadow p-8 text-center mb-6">
          {getStatusIcon()}
          <h2 className="text-2xl font-bold mt-4 mb-2">{getStatusMessage()}</h2>
          
          {status && status.risk_category && (
            <div className="mt-4">
              <span className={`inline-block px-4 py-2 rounded-full font-semibold ${getRiskCategoryColor(status.risk_category)}`}>
                Risk Level: {status.risk_category}
              </span>
              {status.risk_score !== null && (
                <p className="text-gray-600 mt-2">Risk Score: {status.risk_score.toFixed(2)}</p>
              )}
            </div>
          )}
        </div>

        {/* Detailed Report */}
        {report && (
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-xl font-bold mb-4">Verification Report</h3>
            
            {/* Document Info */}
            <div className="mb-6">
              <h4 className="font-semibold mb-2">Document Information</h4>
              <div className="bg-gray-50 p-4 rounded">
                <p><strong>Type:</strong> {report.document_type}</p>
                {report.extracted_fields && (
                  <div className="mt-2">
                    <p><strong>Name:</strong> {report.extracted_fields.name || 'N/A'}</p>
                    <p><strong>DOB:</strong> {report.extracted_fields.dob || 'N/A'}</p>
                  </div>
                )}
              </div>
            </div>

            {/* Verification Checks */}
            <div className="space-y-4">
              {report.verification_results && (
                <>
                  {/* Face Verification */}
                  {report.verification_results.face_verification && (
                    <div className="border-l-4 border-indigo-500 pl-4">
                      <h5 className="font-semibold">Face Verification</h5>
                      <p className="text-sm text-gray-600">
                        Match: {report.verification_results.face_verification.face_match?.match ? 'Yes' : 'No'} 
                        (Confidence: {(report.verification_results.face_verification.confidence * 100).toFixed(1)}%)
                      </p>
                    </div>
                  )}

                  {/* Document Verification */}
                  {report.verification_results.document_verification && (
                    <div className="border-l-4 border-green-500 pl-4">
                      <h5 className="font-semibold">Document Verification</h5>
                      <p className="text-sm text-gray-600">
                        Valid: {report.verification_results.document_verification.is_valid ? 'Yes' : 'No'}
                      </p>
                    </div>
                  )}

                  {/* Forgery Detection */}
                  {report.verification_results.forgery_detection && (
                    <div className="border-l-4 border-purple-500 pl-4">
                      <h5 className="font-semibold">Forgery Detection</h5>
                      <p className="text-sm text-gray-600">
                        Authentic: {report.verification_results.forgery_detection.is_authentic ? 'Yes' : 'No'} 
                        (Confidence: {(report.verification_results.forgery_detection.confidence * 100).toFixed(1)}%)
                      </p>
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Timestamps */}
            <div className="mt-6 pt-6 border-t">
              <h4 className="font-semibold mb-2">Timeline</h4>
              <div className="text-sm text-gray-600 space-y-1">
                <p>Submitted: {new Date(report.timestamps.submitted).toLocaleString()}</p>
                {report.timestamps.completed && (
                  <p>Completed: {new Date(report.timestamps.completed).toLocaleString()}</p>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
