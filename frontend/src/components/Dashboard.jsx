import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { authAPI } from '../api';
import { Shield, Upload, CheckCircle, LogOut } from 'lucide-react';

export default function Dashboard({ onLogout }) {
  const [user, setUser] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const response = await authAPI.getMe();
        setUser(response.data);
      } catch (err) {
        console.error('Failed to fetch user', err);
        onLogout();
      }
    };
    fetchUser();
  }, [onLogout]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <div className="flex items-center">
            <Shield className="h-8 w-8 text-indigo-600 mr-3" />
            <h1 className="text-2xl font-bold text-gray-900">KYC AI</h1>
          </div>
          <button
            onClick={onLogout}
            className="flex items-center text-gray-700 hover:text-gray-900"
          >
            <LogOut className="h-5 w-5 mr-2" />
            Logout
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {user && (
          <div className="bg-white rounded-lg shadow p-6 mb-6">
            <h2 className="text-xl font-semibold mb-2">Welcome, {user.full_name}!</h2>
            <p className="text-gray-600">Email: {user.email}</p>
            <p className="text-gray-600">
              Verification Status: 
              <span className={`ml-2 font-semibold ${user.is_verified ? 'text-green-600' : 'text-yellow-600'}`}>
                {user.is_verified ? 'Verified' : 'Not Verified'}
              </span>
            </p>
          </div>
        )}

        {/* Action Cards */}
        <div className="grid md:grid-cols-2 gap-6">
          <div className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition-shadow cursor-pointer"
               onClick={() => navigate('/kyc/upload')}>
            <div className="flex items-center mb-4">
              <Upload className="h-10 w-10 text-indigo-600 mr-4" />
              <h3 className="text-xl font-semibold">Start KYC Verification</h3>
            </div>
            <p className="text-gray-600">
              Upload your identity documents and selfie to begin the verification process. 
              Our AI will verify your identity in under 5 minutes.
            </p>
            <button className="mt-4 bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700">
              Upload Documents
            </button>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center mb-4">
              <CheckCircle className="h-10 w-10 text-green-600 mr-4" />
              <h3 className="text-xl font-semibold">How It Works</h3>
            </div>
            <ol className="list-decimal list-inside space-y-2 text-gray-600">
              <li>Upload your Aadhaar, Passport, or Driver's License</li>
              <li>Take a selfie for face verification</li>
              <li>Our AI analyzes your documents for authenticity</li>
              <li>Face matching ensures it's really you</li>
              <li>AML/PEP screening for compliance</li>
              <li>Get instant results or manual review if needed</li>
            </ol>
          </div>
        </div>

        {/* Features */}
        <div className="mt-8 bg-white rounded-lg shadow p-6">
          <h3 className="text-xl font-semibold mb-4">Our Technology</h3>
          <div className="grid md:grid-cols-3 gap-4">
            <div className="border-l-4 border-indigo-600 pl-4">
              <h4 className="font-semibold mb-2">AI Document Analysis</h4>
              <p className="text-sm text-gray-600">
                Deep learning models classify and validate documents with 95%+ accuracy
              </p>
            </div>
            <div className="border-l-4 border-green-600 pl-4">
              <h4 className="font-semibold mb-2">Face Recognition</h4>
              <p className="text-sm text-gray-600">
                FaceNet ensures your selfie matches your ID photo with liveness detection
              </p>
            </div>
            <div className="border-l-4 border-purple-600 pl-4">
              <h4 className="font-semibold mb-2">Forgery Detection</h4>
              <p className="text-sm text-gray-600">
                Multi-layer analysis detects manipulated documents and prevents fraud
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
