import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  getCurrentUser,
  setUnauthorizedHandler,
  signIn,
  signOut,
  signUp,
} from '../api'
import { AuthProvider, useAuth } from './AuthContext'

vi.mock('../api', () => ({
  getCurrentUser: vi.fn(),
  setUnauthorizedHandler: vi.fn(),
  signIn: vi.fn(),
  signUp: vi.fn(),
  signOut: vi.fn(),
  getGoogleAuthUrl: vi.fn(() => 'http://localhost/api/v1/auth/google'),
}))

const user = { id: 'u1', name: 'Test User', email: 'test@example.com' }

function Probe() {
  const auth = useAuth()
  return (
    <div>
      <span data-testid="user">{auth.user?.email || 'anonymous'}</span>
      <span data-testid="initializing">{String(auth.initializing)}</span>
      <span data-testid="toasts">{auth.toasts.map(toast => toast.title).join(',')}</span>
      <button onClick={() => auth.signIn({ email: 'test@example.com', password: 'secret' })}>
        Sign in
      </button>
      <button onClick={() => auth.signUp({ name: 'Test', email: 'test@example.com', password: 'secret' })}>
        Sign up
      </button>
      <button onClick={() => auth.signOut()}>Sign out</button>
    </div>
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  getCurrentUser.mockResolvedValue({ user })
  signIn.mockResolvedValue({ user })
  signUp.mockResolvedValue({ user })
  signOut.mockResolvedValue({ success: true })
})

describe('AuthProvider', () => {
  it('restores the session during bootstrap', async () => {
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )

    expect(screen.getByTestId('initializing')).toHaveTextContent('true')
    await waitFor(() => expect(screen.getByTestId('user')).toHaveTextContent(user.email))
    expect(screen.getByTestId('initializing')).toHaveTextContent('false')
  })

  it('updates user state on sign in, sign up, and sign out', async () => {
    getCurrentUser.mockRejectedValue(new Error('no session'))
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('user')).toHaveTextContent('anonymous'))

    fireEvent.click(screen.getByText('Sign in'))
    await waitFor(() => expect(screen.getByTestId('user')).toHaveTextContent(user.email))
    expect(signIn).toHaveBeenCalled()

    fireEvent.click(screen.getByText('Sign out'))
    await waitFor(() => expect(screen.getByTestId('user')).toHaveTextContent('anonymous'))
    expect(signOut).toHaveBeenCalled()
  })

  it('clears the user when the 401 handler fires', async () => {
    getCurrentUser.mockResolvedValue({ user })
    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    )
    await waitFor(() => expect(screen.getByTestId('user')).toHaveTextContent(user.email))

    const handler = setUnauthorizedHandler.mock.calls[0][0]
    await act(async () => {
      handler()
    })

    expect(screen.getByTestId('user')).toHaveTextContent('anonymous')
    expect(screen.getByTestId('toasts')).toHaveTextContent('Session expired')
  })
})
