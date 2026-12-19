import { render, screen, waitFor } from '@testing-library/react'
import React from 'react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { getCurrentUser } from '../api'
import { AuthProvider } from '../context/AuthContext'
import ProtectedRoute from './ProtectedRoute'

vi.mock('../api', () => ({
  getCurrentUser: vi.fn(),
  setUnauthorizedHandler: vi.fn(),
  signIn: vi.fn(),
  signUp: vi.fn(),
  signOut: vi.fn(),
  getGoogleAuthUrl: vi.fn(),
}))

function renderRoute() {
  return render(
    <MemoryRouter initialEntries={['/private']}>
      <AuthProvider>
        <Routes>
          <Route element={<ProtectedRoute />}>
            <Route path="/private" element={<p>Private content</p>} />
          </Route>
          <Route path="/login" element={<p>Login page</p>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('ProtectedRoute', () => {
  it('renders private content for authenticated users', async () => {
    getCurrentUser.mockResolvedValue({
      user: { id: 'u1', name: 'Test', email: 'test@example.com' },
    })
    renderRoute()
    await waitFor(() => expect(screen.getByText('Private content')).toBeInTheDocument())
  })

  it('redirects unauthenticated users to login', async () => {
    getCurrentUser.mockRejectedValue(new Error('unauthorized'))
    renderRoute()
    await waitFor(() => expect(screen.getByText('Login page')).toBeInTheDocument())
  })
})
