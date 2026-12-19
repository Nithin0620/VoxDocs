import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import React from 'react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  askQuestionWithSession,
  createSession,
  getAllSessions,
  getSessionHistory,
} from '../api'
import ChatPage from './ChatPage'

vi.mock('../api', () => ({
  askQuestionWithSession: vi.fn(),
  createSession: vi.fn(),
  deleteSession: vi.fn(),
  getAllSessions: vi.fn(),
  getSessionHistory: vi.fn(),
  speechToText: vi.fn(),
}))

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ pushToast: vi.fn() }),
}))

vi.mock('../hooks/useRecorder', () => ({
  useRecorder: () => ({
    recording: false,
    level: 0,
    error: null,
    start: vi.fn(),
    stop: vi.fn(),
    cancel: vi.fn(),
  }),
}))

const session = {
  id: 's1',
  title: 'Capital question',
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
}

beforeEach(() => {
  vi.clearAllMocks()
  getAllSessions.mockResolvedValue([])
  createSession.mockResolvedValue(session)
  getSessionHistory.mockResolvedValue({
    session,
    messages: [
      {
        id: 'm1',
        question: 'What is the capital of France?',
        answer: 'Paris [S1]',
        sources: ['sample.pdf'],
        confidence: 0.9,
        created_at: new Date().toISOString(),
      },
    ],
  })
  askQuestionWithSession.mockResolvedValue({
    answer: 'Paris [S1]',
    sources: ['sample.pdf'],
    confidence: 0.9,
  })
})

describe('ChatPage', () => {
  it('creates a session and displays the grounded answer', async () => {
    render(
      <MemoryRouter>
        <ChatPage />
      </MemoryRouter>,
    )

    await waitFor(() => expect(screen.getByText('Chats (0)')).toBeInTheDocument())
    fireEvent.change(
      screen.getByPlaceholderText(/Ask a question about your documents/),
      { target: { value: 'What is the capital of France?' } },
    )
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() => expect(createSession).toHaveBeenCalledWith('What is the capital of France?'))
    await waitFor(() =>
      expect(askQuestionWithSession).toHaveBeenCalledWith(
        's1',
        'What is the capital of France?',
        false,
      ),
    )
    await waitFor(() => expect(screen.getByText(/Paris \[S1\]/)).toBeInTheDocument())
    expect(screen.getByText('Chats (1)')).toBeInTheDocument()
  })
})
