import { beforeEach, describe, expect, it, vi } from 'vitest'
import api, {
  askQuestionWithSession,
  getGoogleAuthUrl,
  signIn,
  uploadDocument,
} from '../api'

describe('api helpers', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('maps response detail errors to readable messages', async () => {
    vi.spyOn(api, 'post').mockRejectedValue({
      response: { data: { detail: 'Invalid credentials' } },
    })

    await expect(signIn({ email: 'a@example.com', password: 'bad' })).rejects.toThrow(
      'Invalid credentials',
    )
  })

  it('maps generic errors and network failures', async () => {
    vi.spyOn(api, 'post').mockRejectedValue(new Error('Network Error'))
    await expect(signIn({ email: 'a@example.com', password: 'bad' })).rejects.toThrow(
      'Network Error',
    )
  })

  it('posts session questions with the expected payload', async () => {
    const post = vi.spyOn(api, 'post').mockResolvedValue({
      data: { answer: 'ok', sources: [], confidence: 0.5 },
    })

    const result = await askQuestionWithSession('s1', 'question', true)

    expect(result.answer).toBe('ok')
    expect(post).toHaveBeenCalledWith('/ask/session', {
      session_id: 's1',
      question: 'question',
      include_audio: true,
    })
  })

  it('reports upload progress and rejects invalid files', async () => {
    let onUploadProgress
    vi.spyOn(api, 'post').mockImplementation(async (url, formData, options) => {
      onUploadProgress = options.onUploadProgress
      return { data: { success: true } }
    })

    const file = new File(['pdf'], 'a.pdf', { type: 'application/pdf' })
    const onProgress = vi.fn()
    const result = await uploadDocument(file, { onProgress })
    onUploadProgress({ loaded: 5, total: 10 })

    expect(result.success).toBe(true)
    expect(onProgress).toHaveBeenCalledWith(50)

    vi.spyOn(api, 'post').mockRejectedValue({
      response: { data: { detail: 'Only PDF files are supported' } },
    })
    await expect(uploadDocument(file)).rejects.toThrow('Only PDF files are supported')
  })

  it('builds the Google auth URL from the API prefix', () => {
    expect(getGoogleAuthUrl()).toMatch(/\/api\/v1\/auth\/google$/)
  })
})
