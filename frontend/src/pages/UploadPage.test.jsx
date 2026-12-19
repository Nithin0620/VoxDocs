import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import React from 'react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { getUploadStatus, uploadDocument } from '../api'
import UploadPage from './UploadPage'

vi.mock('../api', () => ({
  uploadDocument: vi.fn(),
  getUploadStatus: vi.fn(),
}))

const pushToast = vi.fn()
vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ pushToast }),
}))

beforeEach(() => {
  vi.clearAllMocks()
  uploadDocument.mockResolvedValue({ success: true, chunks_created: 2 })
  getUploadStatus.mockResolvedValue({
    status: 'ready',
    statistics: { rag: { total_vectors: 2 } },
  })
})

describe('UploadPage', () => {
  it('uploads a selected PDF and shows indexed success', async () => {
    const { container } = render(
      <MemoryRouter>
        <UploadPage />
      </MemoryRouter>,
    )

    const input = container.querySelector('input[type="file"]')
    const file = new File(['%PDF-1.4 test'], 'sample.pdf', { type: 'application/pdf' })
    fireEvent.change(input, { target: { files: [file] } })

    fireEvent.click(screen.getByRole('button', { name: /Upload & Index 1 PDF/ }))

    await waitFor(() => expect(uploadDocument).toHaveBeenCalledWith(file, expect.any(Object)))
    await waitFor(() => expect(screen.getByText('Indexed Successfully')).toBeInTheDocument())
    expect(pushToast).toHaveBeenCalledWith(expect.objectContaining({ type: 'success' }))
  })

  it('rejects non-PDF files', async () => {
    const { container } = render(
      <MemoryRouter>
        <UploadPage />
      </MemoryRouter>,
    )
    const input = container.querySelector('input[type="file"]')
    fireEvent.change(input, {
      target: { files: [new File(['text'], 'notes.txt', { type: 'text/plain' })] },
    })

    expect(screen.getByText('Please select one or more PDF files.')).toBeInTheDocument()
    expect(uploadDocument).not.toHaveBeenCalled()
  })
})
