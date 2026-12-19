import { expect, test } from '@playwright/test'

const user = {
  id: 'u1',
  name: 'Test User',
  email: 'test@example.com',
  provider: 'local',
  profilePic: null,
  createdAt: new Date().toISOString(),
}

const session = {
  id: 's1',
  title: 'Capital question',
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
}

const answer = {
  answer: 'Paris [S1]',
  sources: ['sample.pdf (chunk 0, page 1): "Paris is the capital of France."'],
  confidence: 0.9,
}

async function json(route, body, status = 200) {
  await route.fulfill({
    status,
    contentType: 'application/json',
    body: JSON.stringify(body),
  })
}

test('signup, upload, ask, and revisit history', async ({ page }) => {
  let signedIn = false
  let sessionCreated = false
  let questionStored = false

  await page.route('**/api/v1/auth/me', route => {
    if (signedIn) return json(route, { success: true, user })
    return json(route, { success: false, message: 'Unauthorized' }, 401)
  })
  await page.route('**/api/v1/auth/signup', async route => {
    signedIn = true
    await json(route, { success: true, message: 'Account created', user })
  })
  await page.route('**/api/v1/upload/status', route =>
    json(route, {
      status: 'ready',
      statistics: { rag: { total_vectors: 1 }, documents: { total_documents: 1 } },
    }),
  )
  await page.route('**/api/v1/upload/', route =>
    json(route, {
      success: true,
      filename: 'sample.pdf',
      message: 'Document processed successfully',
      chunks_created: 1,
      timestamp: new Date().toISOString(),
    }),
  )
  await page.route('**/api/v1/session/new', async route => {
    sessionCreated = true
    await json(route, session)
  })
  await page.route('**/api/v1/session', route =>
    json(route, sessionCreated ? [session] : []),
  )
  await page.route('**/api/v1/session/s1', route =>
    json(route, {
      session,
      messages: questionStored
        ? [
            {
              id: 'm1',
              question: 'What is the capital of France?',
              answer: answer.answer,
              sources: answer.sources,
              confidence: answer.confidence,
              created_at: new Date().toISOString(),
            },
          ]
        : [],
    }),
  )
  await page.route('**/api/v1/ask/session', async route => {
    questionStored = true
    await json(route, answer)
  })

  await page.goto('/signup')
  await page.getByLabel('Full name').fill('Test User')
  await page.getByLabel('Email address').fill('test@example.com')
  await page.getByLabel('Password', { exact: true }).fill('Password123!')
  await page.getByLabel('Confirm password').fill('Password123!')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL(/\/dashboard$/)

  await page.goto('/upload')
  await page.locator('input[type="file"]').setInputFiles({
    name: 'sample.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from('%PDF-1.4 fixture'),
  })
  await page.getByRole('button', { name: /Upload & Index 1 PDF/ }).click()
  await expect(page.getByText('Indexed Successfully')).toBeVisible()

  await page.goto('/ask')
  await page
    .getByPlaceholder(/Ask a question about your documents/)
    .fill('What is the capital of France?')
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(page.getByText('Paris [S1]')).toBeVisible()

  await page.reload()
  await expect(page.getByText('Paris [S1]')).toBeVisible()
  await expect(page.getByText('Chats (1)')).toBeVisible()
})
