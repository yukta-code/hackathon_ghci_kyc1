import React, { useRef, useState, useEffect } from 'react';
import { Camera, X, Check, RotateCw } from 'lucide-react';

export default function CameraCapture({ onCapture, onClose }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [stream, setStream] = useState(null);
  const [capturedImage, setCapturedImage] = useState(null);
  const [error, setError] = useState('');
  const [facingMode, setFacingMode] = useState('user'); // 'user' for front camera, 'environment' for back

  useEffect(() => {
    startCamera();
    return () => {
      stopCamera();
    };
  }, [facingMode]);

  const startCamera = async () => {
    try {
      setError('');
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: facingMode,
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });
      
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err) {
      console.error('Camera error:', err);
      setError('Failed to access camera. Please check permissions.');
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    
    if (video && canvas) {
      const context = canvas.getContext('2d');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      
      // Draw the video frame to canvas
      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      
      // Convert to blob
      canvas.toBlob((blob) => {
        const url = URL.createObjectURL(blob);
        setCapturedImage(url);
        stopCamera();
      }, 'image/jpeg', 0.95);
    }
  };

  const retakePhoto = () => {
    setCapturedImage(null);
    startCamera();
  };

  const confirmPhoto = () => {
    const canvas = canvasRef.current;
    canvas.toBlob((blob) => {
      const file = new File([blob], `selfie_${Date.now()}.jpg`, { type: 'image/jpeg' });
      onCapture(file);
      onClose();
    }, 'image/jpeg', 0.95);
  };

  const switchCamera = () => {
    setFacingMode(prev => prev === 'user' ? 'environment' : 'user');
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-90 z-50 flex items-center justify-center">
      <div className="relative w-full h-full max-w-4xl flex flex-col">
        {/* Header */}
        <div className="absolute top-0 left-0 right-0 z-10 p-4 flex justify-between items-center">
          <h3 className="text-white text-xl font-semibold">
            {capturedImage ? 'Review Photo' : 'Take Selfie'}
          </h3>
          <button
            onClick={onClose}
            className="text-white hover:text-gray-300 p-2 rounded-full bg-black bg-opacity-50"
          >
            <X className="h-6 w-6" />
          </button>
        </div>

        {/* Camera/Preview Area */}
        <div className="flex-1 flex items-center justify-center p-4">
          <div className="relative w-full max-w-2xl">
            {error && (
              <div className="bg-red-500 text-white p-4 rounded-lg mb-4">
                {error}
              </div>
            )}

            {!capturedImage ? (
              <>
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  className="w-full h-auto rounded-lg shadow-2xl"
                  style={{ transform: facingMode === 'user' ? 'scaleX(-1)' : 'none' }}
                />
                {/* Face guide overlay */}
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                  <div className="w-64 h-80 border-4 border-white border-dashed rounded-full opacity-50"></div>
                </div>
              </>
            ) : (
              <img
                src={capturedImage}
                alt="Captured"
                className="w-full h-auto rounded-lg shadow-2xl"
              />
            )}
            
            <canvas ref={canvasRef} className="hidden" />
          </div>
        </div>

        {/* Controls */}
        <div className="p-6 flex justify-center items-center gap-4">
          {!capturedImage ? (
            <>
              {/* Switch Camera Button */}
              <button
                onClick={switchCamera}
                className="p-4 bg-gray-700 text-white rounded-full hover:bg-gray-600 transition"
                title="Switch Camera"
              >
                <RotateCw className="h-6 w-6" />
              </button>

              {/* Capture Button */}
              <button
                onClick={capturePhoto}
                disabled={!!error}
                className="p-8 bg-white rounded-full hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed transition shadow-lg"
              >
                <Camera className="h-10 w-10 text-indigo-600" />
              </button>

              <div className="w-16"></div> {/* Spacer for symmetry */}
            </>
          ) : (
            <>
              {/* Retake Button */}
              <button
                onClick={retakePhoto}
                className="px-6 py-3 bg-gray-700 text-white rounded-lg hover:bg-gray-600 flex items-center gap-2 transition"
              >
                <X className="h-5 w-5" />
                Retake
              </button>

              {/* Confirm Button */}
              <button
                onClick={confirmPhoto}
                className="px-6 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 flex items-center gap-2 transition"
              >
                <Check className="h-5 w-5" />
                Use Photo
              </button>
            </>
          )}
        </div>

        {/* Instructions */}
        {!capturedImage && !error && (
          <div className="p-4 bg-black bg-opacity-50 text-center">
            <p className="text-white text-sm">
              Position your face within the oval guide and click the camera button
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
