import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { kycAPI } from '../api';
import { Upload, FileText, Camera, ArrowLeft, Video } from 'lucide-react';
import CameraCapture from './CameraCapture';

export default function KYCUpload() {
  const [documentFile, setDocumentFile] = useState(null);
  const [selfieFile, setSelfieFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [showCamera, setShowCamera] = useState(false);
  const navigate = useNavigate();

  const onDocumentDrop = (acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      setDocumentFile(acceptedFiles[0]);
    }
  };

  const onSelfieDrop = (acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      setSelfieFile(acceptedFiles[0]);
    }
  };

  const handleCameraCapture = (file) => {
    setSelfieFile(file);
    setShowCamera(false);
  };

  const documentDropzone = useDropzone({
    onDrop: onDocumentDrop,
    accept: { 
      'image/*': ['.jpg', '.jpeg', '.png'],
      'application/pdf': ['.pdf']
    },
    maxFiles: 1
  });

  const selfieDropzone = useDropzone({
    onDrop: onSelfieDrop,
    accept: { 
      'image/*': ['.jpg', '.jpeg', '.png'],
      'application/pdf': ['.pdf']
    },
    maxFiles: 1
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!documentFile || !selfieFile) {
      setError('Please upload both document and selfie');
      return;
    }

    setUploading(true);
    setError('');

    const formData = new FormData();
    formData.append('document_image', documentFile);
    formData.append('selfie_image', selfieFile);

    try {
      const uploadResponse = await kycAPI.uploadDocuments(formData);
      const kycId = uploadResponse.data.kyc_id;
      console.log('Upload successful, KYC ID:', kycId);
      
      // Start verification
      try {
        console.log('Starting verification for KYC ID:', kycId);
        const verifyResponse = await kycAPI.verifyKYC(kycId);
        console.log('Verification started successfully:', verifyResponse.data);
      } catch (verifyError) {
        console.error('Verification trigger failed:', verifyError);
        // Continue to status page even if verification trigger fails
        // The status page can show an error or allow manual retry
      }
      
      // Navigate to status page
      navigate(`/kyc/status/${kycId}`);
    } catch (err) {
      console.error('Upload error:', err);
      setError(err.response?.data?.detail || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <>
      {showCamera && (
        <CameraCapture
          onCapture={handleCameraCapture}
          onClose={() => setShowCamera(false)}
        />
      )}
      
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
        <div className="bg-white rounded-lg shadow p-8">
          <h2 className="text-2xl font-bold mb-6">Upload KYC Documents</h2>

          {error && (
            <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Document Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Identity Document (Aadhaar/Passport/Driver's License)
              </label>
              <div
                {...documentDropzone.getRootProps()}
                className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
                  documentFile ? 'border-green-500 bg-green-50' : 'border-gray-300 hover:border-indigo-500'
                }`}
              >
                <input {...documentDropzone.getInputProps()} />
                <FileText className="mx-auto h-12 w-12 text-gray-400 mb-4" />
                {documentFile ? (
                  <p className="text-green-600 font-medium">{documentFile.name}</p>
                ) : (
                  <>
                    <p className="text-gray-600">Drag & drop your document here</p>
                    <p className="text-sm text-gray-500 mt-1">or click to browse</p>
                  </>
                )}
              </div>
            </div>

            {/* Selfie Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Selfie Photo
              </label>
              
              {selfieFile ? (
                <div className="border-2 border-green-500 bg-green-50 rounded-lg p-8 text-center">
                  <Camera className="mx-auto h-12 w-12 text-green-600 mb-4" />
                  <p className="text-green-600 font-medium mb-4">{selfieFile.name}</p>
                  <button
                    type="button"
                    onClick={() => setSelfieFile(null)}
                    className="text-sm text-red-600 hover:text-red-800"
                  >
                    Remove
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Live Camera Option */}
                  <button
                    type="button"
                    onClick={() => setShowCamera(true)}
                    className="border-2 border-indigo-500 bg-indigo-50 rounded-lg p-8 text-center hover:bg-indigo-100 transition-colors"
                  >
                    <Video className="mx-auto h-12 w-12 text-indigo-600 mb-4" />
                    <p className="text-indigo-600 font-medium">Take Live Photo</p>
                    <p className="text-sm text-indigo-500 mt-1">Use your camera</p>
                  </button>

                  {/* Upload Option */}
                  <div
                    {...selfieDropzone.getRootProps()}
                    className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center cursor-pointer hover:border-indigo-500 transition-colors"
                  >
                    <input {...selfieDropzone.getInputProps()} />
                    <Camera className="mx-auto h-12 w-12 text-gray-400 mb-4" />
                    <p className="text-gray-600 font-medium">Upload Photo</p>
                    <p className="text-sm text-gray-500 mt-1">Choose from files</p>
                  </div>
                </div>
              )}
            </div>

            {/* Tips */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <h4 className="font-semibold text-blue-900 mb-2">Tips for best results:</h4>
              <ul className="text-sm text-blue-800 space-y-1">
                <li>• Ensure good lighting - avoid shadows and glare</li>
                <li>• Document should be clearly visible and not cropped</li>
                <li>• Face should be clearly visible in the selfie</li>
                <li>• Use a plain background for selfie</li>
                <li>• Images should be in focus and not blurry</li>
              </ul>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={uploading || !documentFile || !selfieFile}
              className="w-full bg-indigo-600 text-white py-3 px-4 rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {uploading ? (
                <>Processing...</>
              ) : (
                <>
                  <Upload className="mr-2 h-5 w-5" />
                  Upload & Verify
                </>
              )}
            </button>
          </form>
        </div>
      </main>
    </div>
    </>
  );
}
