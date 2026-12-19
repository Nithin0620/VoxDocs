import http from 'k6/http'
import { check, sleep } from 'k6'
import { Rate, Trend } from 'k6/metrics'

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000'
const USER_EMAIL = __ENV.USER_EMAIL
const USER_PASSWORD = __ENV.USER_PASSWORD
const SAMPLE_PDF = __ENV.SAMPLE_PDF || 'tests/fixtures/sample.pdf'
const pdf = open(SAMPLE_PDF, 'b')

if (!USER_EMAIL || !USER_PASSWORD) {
  throw new Error('Set USER_EMAIL and USER_PASSWORD for the load test')
}

const errorRate = new Rate('errors')
const askDuration = new Trend('ask_duration')
const uploadDuration = new Trend('upload_duration')

let loggedIn = false

export const options = {
  scenarios: {
    ask: {
      executor: 'ramping-vus',
      exec: 'ask',
      startVUs: 1,
      stages: [
        { duration: '30s', target: 5 },
        { duration: '1m', target: 5 },
        { duration: '10s', target: 0 },
      ],
      gracefulRampDown: '10s',
    },
    upload: {
      executor: 'ramping-vus',
      exec: 'upload',
      startTime: '10s',
      startVUs: 1,
      stages: [
        { duration: '30s', target: 3 },
        { duration: '1m', target: 3 },
        { duration: '10s', target: 0 },
      ],
      gracefulRampDown: '10s',
    },
  },
  thresholds: {
    errors: ['rate<0.01'],
    ask_duration: ['p(95)<3000'],
    upload_duration: ['p(95)<10000'],
  },
}

function login() {
  const response = http.post(
    `${BASE_URL}/api/v1/auth/login`,
    JSON.stringify({ email: USER_EMAIL, password: USER_PASSWORD }),
    { headers: { 'Content-Type': 'application/json' }, tags: { endpoint: 'login' } },
  )
  loggedIn = check(response, { 'login succeeds': (res) => res.status === 200 })
  if (!loggedIn) {
    throw new Error(`Login failed: ${response.status} ${response.body}`)
  }
}

export function ask() {
  if (!loggedIn) {
    login()
  }
  const response = http.post(
    `${BASE_URL}/api/v1/ask/`,
    JSON.stringify({ question: 'What is the main topic of this document?' }),
    {
      headers: { 'Content-Type': 'application/json' },
      tags: { endpoint: 'ask' },
    },
  )
  askDuration.add(response.timings.duration)
  const ok = check(response, { 'ask succeeds': (res) => res.status === 200 })
  errorRate.add(!ok)
  sleep(1)
}

export function upload() {
  if (!loggedIn) {
    login()
  }
  const form = new FormData()
  form.append('file', http.file(pdf, 'sample.pdf', 'application/pdf'))
  const headers = form.headers()
  const response = http.post(`${BASE_URL}/api/v1/upload/`, form.body(), {
    headers,
    tags: { endpoint: 'upload' },
  })
  uploadDuration.add(response.timings.duration)
  const ok = check(response, { 'upload succeeds': (res) => res.status === 200 })
  errorRate.add(!ok)
  sleep(2)
}
