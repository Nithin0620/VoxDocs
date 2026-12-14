import React from 'react'
import { MotionConfig } from 'framer-motion'
import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './components/AppLayout'
import AuthCallback from './pages/AuthCallback'
import LoginPage from './pages/LoginPage'
import ProtectedRoute from './components/ProtectedRoute'
import SignupPage from './pages/SignupPage'
import Home from './pages/Home'
import LandingPage from './pages/LandingPage'
import UploadPage from './pages/UploadPage'
import DocumentsPage from './pages/DocumentsPage'
import ChatPage from './pages/ChatPage'
import VoicePage from './pages/VoicePage'
import ToastStack from './components/ToastStack'
import { useAuth } from './context/AuthContext'
import Loading from './components/Loading'

function AppRedirect() {
  const { isAuthenticated, initializing } = useAuth()

  if (initializing) {
    return <Loading message="Loading VoxDocs..." />
  }

  return <Navigate to={isAuthenticated ? '/dashboard' : '/'} replace />
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ToastStack />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/auth/callback" element={<AuthCallback />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route path="/dashboard" element={<Home />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/ask" element={<ChatPage />} />
            <Route path="/sessions" element={<Navigate to="/ask" replace />} />
            <Route path="/voice" element={<VoicePage />} />
          </Route>
        </Route>
        <Route path="*" element={<AppRedirect />} />
      </Routes>
    </MotionConfig>
  )
}
