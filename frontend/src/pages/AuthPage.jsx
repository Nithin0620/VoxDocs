import React, { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { EyeIcon, EyeOffIcon, GoogleIcon, LockIcon, MailIcon, UserIcon } from '../components/AuthIcon'
import { useAuth } from '../context/AuthContext'

const AUTH_BARS = [32, 68, 48, 92, 60, 84, 40, 96, 64, 50, 78, 44]

function AuthField({ icon, label, type = 'text', value, onChange, placeholder, autoComplete, error, rightSlot }) {
  return (
    <label className="block">
      <span className="mb-2 block text-xs font-bold uppercase tracking-[0.14em] text-[#0D1F1A]/75">
        {label}
      </span>
      <div
        className={`flex items-center gap-3 rounded-2xl border bg-white/85 px-4 py-3 shadow-[0_10px_28px_rgba(13,31,26,0.04)] transition focus-within:border-[#0F9D7A] focus-within:ring-4 focus-within:ring-[#0F9D7A]/15 ${
          error ? 'border-rose-400' : 'border-[#0D1F1A]/12'
        }`}
      >
        <span className="text-[#0D1F1A]/45">{icon}</span>
        <input
          type={type}
          value={value}
          onChange={onChange}
          placeholder={placeholder}
          autoComplete={autoComplete}
          className="w-full bg-transparent text-[15px] text-[#0D1F1A] outline-none placeholder:text-[#0D1F1A]/35"
        />
        {rightSlot}
      </div>
      {error ? <div className="mt-1.5 text-xs font-semibold text-rose-600">{error}</div> : null}
    </label>
  )
}

export default function AuthPage({ mode = 'login' }) {
  const isSignup = mode === 'signup'
  const { signIn, signUp, startGoogleLogin, pushToast, isAuthenticated, initializing } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [queryErrorShown, setQueryErrorShown] = useState(false)
  const [loading, setLoading] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '', confirmPassword: '' })
  const [errors, setErrors] = useState({})

  const fromPath = useMemo(() => location.state?.from?.pathname || '/dashboard', [location.state])

  useEffect(() => {
    if (initializing) return
    if (isAuthenticated) {
      navigate('/dashboard', { replace: true })
      return
    }
    if (queryErrorShown) return
    const params = new URLSearchParams(location.search)
    const error = params.get('error')
    if (error) {
      pushToast({ type: 'error', title: 'Authentication error', message: error })
      setQueryErrorShown(true)
      navigate(location.pathname, { replace: true })
    }
  }, [initializing, isAuthenticated, location.pathname, location.search, navigate, pushToast, queryErrorShown])

  function updateField(field, value) {
    setForm(previous => ({ ...previous, [field]: value }))
  }

  function validate() {
    const nextErrors = {}

    if (isSignup && form.name.trim().length < 2) {
      nextErrors.name = 'Please enter your full name.'
    }

    if (!form.email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      nextErrors.email = 'Enter a valid email address.'
    }

    if (form.password.length < 8) {
      nextErrors.password = 'Password must be at least 8 characters.'
    }

    if (isSignup && form.password !== form.confirmPassword) {
      nextErrors.confirmPassword = 'Passwords do not match.'
    }

    setErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (!validate()) return

    setLoading(true)
    try {
      if (isSignup) {
        await signUp({ name: form.name, email: form.email, password: form.password })
      } else {
        await signIn({ email: form.email, password: form.password })
      }
      pushToast({
        type: 'success',
        title: isSignup ? 'Account ready' : 'Signed in',
        message: isSignup ? 'You can start using VoxDocs now.' : 'Welcome back to VoxDocs.',
      })
      navigate(fromPath, { replace: true })
    } catch (error) {
      pushToast({ type: 'error', title: 'Authentication failed', message: error.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-white px-4 py-6 text-[#0D1F1A] sm:px-6 lg:px-8">
      {/* Subtle acoustic glass ambient orbs */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute right-[8%] top-12 h-[420px] w-[420px] rounded-full bg-[#0F9D7A]/[0.07] blur-[110px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute bottom-10 left-[4%] h-[320px] w-[320px] rounded-full bg-[#0D1F1A]/[0.05] blur-[100px]"
      />

      <div className="relative mx-auto grid min-h-[calc(100vh-3rem)] w-full max-w-7xl grid-cols-1 items-stretch gap-8 lg:grid-cols-[1.05fr_0.95fr]">
        {/* Left Deep Forest Glass Showcase */}
        <motion.section
          initial={{ opacity: 0, x: -18 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
          className="relative hidden overflow-hidden rounded-[2.25rem] border border-[#0D1F1A]/15 bg-[#0D1F1A] p-10 text-white shadow-[0_32px_90px_rgba(13,31,26,0.18)] lg:flex lg:flex-col lg:justify-between"
        >
          <img
            src="/images/footer-bg.jpg"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-55"
          />
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 bg-gradient-to-br from-[#0D1F1A]/90 via-[#0D1F1A]/70 to-[#0D1F1A]/95"
          />

          <div className="relative z-10">
            <div className="flex items-center justify-between">
              <Link to="/" className="inline-flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-white/20 bg-white/10 backdrop-blur-xl">
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
                    <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#FFFFFF" />
                    <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
                    <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#FFFFFF" />
                    <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
                  </svg>
                </span>
                <span className="text-lg font-bold tracking-tight text-white">
                  Vox<span className="text-[#0F9D7A]">Docs</span>
                </span>
              </Link>

              <Link
                to="/"
                className="rounded-full border border-white/20 bg-white/10 px-4 py-1.5 text-xs font-semibold text-white/85 backdrop-blur-md transition hover:border-[#0F9D7A] hover:text-white"
              >
                ← Back to Home
              </Link>
            </div>

            <div className="mt-10 inline-flex items-center gap-2 rounded-full border border-[#0F9D7A]/40 bg-[#0F9D7A]/15 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.2em] text-[#0F9D7A]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#0F9D7A]" />
              Acoustic Workspace Access
            </div>

            <h1 className="mt-6 max-w-xl text-4xl font-bold leading-[1.08] tracking-tight text-white xl:text-5xl">
              Keep every document conversation in one private workspace.
            </h1>
            <p className="mt-5 max-w-lg text-base leading-relaxed text-white/70">
              Sign in with email or Google OAuth. Your PDFs, semantic vector chunks,
              and voice sessions stay isolated behind your own JWT workspace.
            </p>
          </div>

          <div className="relative z-10 space-y-5">
            {/* Live Acoustic Waveform Strip */}
            <div className="rounded-2xl border border-white/15 bg-white/[0.06] p-4 backdrop-blur-xl">
              <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-white/75">
                <span>Whisper + ElevenLabs Pipeline</span>
                <span className="text-[#0F9D7A]">Encrypted JWT</span>
              </div>
              <div className="mt-3 flex h-7 items-end justify-between gap-1.5">
                {AUTH_BARS.map((h, idx) => (
                  <motion.span
                    key={idx}
                    animate={{ height: [`${h * 0.4}%`, `${h}%`, `${h * 0.45}%`] }}
                    transition={{
                      duration: 1.1 + (idx % 4) * 0.18,
                      repeat: Infinity,
                      ease: 'easeInOut',
                      delay: idx * 0.05,
                    }}
                    className={`w-full rounded-full ${idx % 3 === 0 ? 'bg-[#0F9D7A]' : 'bg-white/75'}`}
                  />
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3.5 text-sm">
              {[
                ['JWT HttpOnly Auth', 'Protected session cookies & routes'],
                ['Google OAuth 2.0', 'Instant sign-in with auto-provisioning'],
                ['Per-User Vectors', 'Qdrant & FAISS namespace filtering'],
                ['Voice + RAG Ready', 'Whisper STT, Groq LLM & ElevenLabs'],
              ].map(([title, description]) => (
                <div
                  key={title}
                  className="rounded-2xl border border-white/12 bg-white/[0.06] p-4 backdrop-blur-xl"
                >
                  <div className="font-bold text-white">{title}</div>
                  <div className="mt-1 text-xs leading-relaxed text-white/65">{description}</div>
                </div>
              ))}
            </div>
          </div>
        </motion.section>

        {/* Right Glassmorphic Auth Form */}
        <motion.section
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
          className="flex flex-col items-center justify-center"
        >
          <div className="mb-4 flex w-full max-w-xl items-center justify-between lg:hidden">
            <Link to="/" className="inline-flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#0D1F1A]/15 bg-white shadow-sm">
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
                  <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#0D1F1A" />
                  <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
                  <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#0D1F1A" />
                  <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
                </svg>
              </span>
              <span className="text-base font-bold tracking-tight text-[#0D1F1A]">
                Vox<span className="text-[#0F9D7A]">Docs</span>
              </span>
            </Link>
            <Link to="/" className="text-xs font-semibold text-[#0D1F1A]/70 hover:text-[#0F9D7A]">
              ← Back to Home
            </Link>
          </div>

          <div className="w-full max-w-xl rounded-[2.25rem] border border-[#0D1F1A]/12 bg-white/80 p-6 shadow-[0_28px_80px_rgba(13,31,26,0.08)] backdrop-blur-2xl sm:p-9">
            <div className="mb-7 flex items-center justify-between">
              <div>
                <div className="text-xs font-bold uppercase tracking-[0.24em] text-[#0F9D7A]">
                  {isSignup ? 'Get Started' : 'Member Sign In'}
                </div>
                <h2 className="mt-2 text-3xl font-bold tracking-tight text-[#0D1F1A]">
                  {isSignup ? 'Create your account' : 'Welcome back'}
                </h2>
                <p className="mt-1.5 text-sm text-[#0D1F1A]/65">
                  {isSignup
                    ? 'Create an account to launch your private acoustic document workspace.'
                    : 'Sign in to resume your documents and voice sessions.'}
                </p>
              </div>
              <div className="hidden h-12 w-12 items-center justify-center rounded-2xl bg-[#0D1F1A] text-white shadow-md sm:flex">
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
                  <rect x="4" y="8" width="2.4" height="8" rx="1.2" fill="#FFFFFF" />
                  <rect x="8.8" y="4" width="2.4" height="16" rx="1.2" fill="#0F9D7A" />
                  <rect x="13.6" y="6.5" width="2.4" height="11" rx="1.2" fill="#FFFFFF" />
                  <rect x="18.4" y="9.5" width="2.4" height="5" rx="1.2" fill="#0F9D7A" />
                </svg>
              </div>
            </div>

            <button
              type="button"
              onClick={startGoogleLogin}
              className="group flex w-full items-center justify-center gap-3 rounded-2xl border border-[#0D1F1A]/15 bg-white px-4 py-3.5 text-[15px] font-semibold text-[#0D1F1A] shadow-[0_10px_28px_rgba(13,31,26,0.05)] transition duration-200 hover:-translate-y-0.5 hover:border-[#0F9D7A] hover:shadow-[0_14px_34px_rgba(13,31,26,0.09)]"
            >
              <GoogleIcon className="h-5 w-5 transition-transform duration-200 group-hover:scale-105" />
              Continue with Google
            </button>
            <p className="mt-2 text-center text-[11px] font-semibold text-[#0D1F1A]/45">
              Google accounts are linked by verified email address.
            </p>

            <div className="my-6 flex items-center gap-4 text-[11px] font-bold uppercase tracking-[0.22em] text-[#0D1F1A]/40">
              <span className="h-px flex-1 bg-[#0D1F1A]/10" />
              or use email
              <span className="h-px flex-1 bg-[#0D1F1A]/10" />
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {isSignup ? (
                <AuthField
                  icon={<UserIcon />}
                  label="Full name"
                  value={form.name}
                  onChange={event => updateField('name', event.target.value)}
                  placeholder="Jordan Miles"
                  autoComplete="name"
                  error={errors.name}
                />
              ) : null}

              <AuthField
                icon={<MailIcon />}
                label="Email address"
                type="email"
                value={form.email}
                onChange={event => updateField('email', event.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
                error={errors.email}
              />

              <AuthField
                icon={<LockIcon />}
                label="Password"
                type={showPassword ? 'text' : 'password'}
                value={form.password}
                onChange={event => updateField('password', event.target.value)}
                placeholder="Enter your password"
                autoComplete={isSignup ? 'new-password' : 'current-password'}
                error={errors.password}
                rightSlot={
                  <button
                    type="button"
                    onClick={() => setShowPassword(previous => !previous)}
                    className="rounded-full p-2 text-[#0D1F1A]/50 transition hover:bg-[#0D1F1A]/5 hover:text-[#0D1F1A]"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOffIcon /> : <EyeIcon />}
                  </button>
                }
              />

              {isSignup && !errors.password ? (
                <p className="-mt-2 text-[11px] font-semibold text-[#0D1F1A]/50">
                  Use 8–128 characters. Avoid reuse from other sites.
                </p>
              ) : null}

              {isSignup ? (
                <AuthField
                  icon={<LockIcon />}
                  label="Confirm password"
                  type={showPassword ? 'text' : 'password'}
                  value={form.confirmPassword}
                  onChange={event => updateField('confirmPassword', event.target.value)}
                  placeholder="Repeat your password"
                  autoComplete="new-password"
                  error={errors.confirmPassword}
                />
              ) : null}

              <button
                type="submit"
                disabled={loading}
                className="mt-2 flex w-full items-center justify-center rounded-2xl bg-[#0D1F1A] px-4 py-3.5 text-[15px] font-semibold text-white shadow-[0_14px_30px_rgba(13,31,26,0.18)] transition duration-200 hover:-translate-y-0.5 hover:bg-[#0F9D7A] disabled:cursor-not-allowed disabled:opacity-65"
              >
                {loading ? 'Please wait...' : isSignup ? 'Create account' : 'Sign in'}
              </button>
            </form>

            <div className="mt-6 text-center text-sm text-[#0D1F1A]/65">
              {isSignup ? 'Already have an account?' : 'Need an account?'}{' '}
              <Link
                to={isSignup ? '/login' : '/signup'}
                className="font-bold text-[#0F9D7A] transition hover:text-[#0D1F1A]"
              >
                {isSignup ? 'Sign in' : 'Create one'}
              </Link>
            </div>
          </div>
        </motion.section>
      </div>
    </div>
  )
}
