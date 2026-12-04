
import { useState } from 'react'
import { Leaf, Eye, EyeOff, ArrowRight, LoaderCircle } from 'lucide-react'
import './Auth.css'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function Auth({ onLogin }) {
  const [signup, setSignup] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')

    try {
      const response = await fetch(
        `${API}/api/auth/${signup ? 'signup' : 'login'}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(
            signup ? { name, email, password } : { email, password }
          )
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Please check your account details.'
        )
      }

      onLogin(data.access_token, data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-page">
      <section className="auth-intro">
        <div className="auth-logo"><Leaf size={32} /> FoodInsightAI</div>
        <div>
          <span className="auth-eyebrow">YOUR INTELLIGENT FOOD COMPANION</span>
          <h1>Eat smarter.<br />Cook better.<br />Live healthier.</h1>
          <p>Discover personalized recipes, explore nutrition and make informed food choices with knowledge-grounded AI.</p>
          <div className="auth-features">
            <span>10,000 recipes</span>
            <span>Personalized recommendations</span>
            <span>USDA nutrition knowledge</span>
          </div>
        </div>
        <small>FoodInsightAI · Academic project prototype</small>
      </section>

      <section className="auth-panel">
        <form className="auth-form" onSubmit={submit}>
          <div className="auth-symbol"><Leaf size={30} /></div>
          <h2>{signup ? 'Create your account' : 'Welcome back'}</h2>
          <p>{signup ? 'Start your personalized food journey.' : 'Sign in to your personal food workspace.'}</p>

          {error && <div className="auth-error" role="alert">{error}</div>}

          {signup && (
            <label>
              Full name
              <input
                value={name}
                onChange={e => setName(e.target.value)}
                placeholder="Enter your name"
                autoComplete="name"
                minLength={2}
                maxLength={100}
                required
              />
            </label>
          )}

          <label>
            Email address
            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </label>

          <label>
            Password
            <div className="auth-password">
              <input
                type={visible ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder={signup ? 'At least 8 characters' : 'Enter your password'}
                autoComplete={signup ? 'new-password' : 'current-password'}
                minLength={signup ? 8 : 1}
                maxLength={128}
                required
              />
              <button
                type="button"
                aria-label={visible ? 'Hide password' : 'Show password'}
                onClick={() => setVisible(!visible)}
              >
                {visible ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>
          </label>

          <button className="auth-submit" disabled={busy}>
            {busy ? <LoaderCircle className="spin" size={20} /> : (
              <>
                {signup ? 'Create account' : 'Sign in'}
                <ArrowRight size={19} />
              </>
            )}
          </button>

          <div className="auth-switch">
            {signup ? 'Already have an account?' : 'New to FoodInsightAI?'}
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setSignup(!signup)
                setError('')
                setPassword('')
              }}
            >
              {signup ? 'Sign in' : 'Create account'}
            </button>
          </div>

          <small className="auth-note">
            Academic prototype. Verify nutrition and allergy information independently.
          </small>
        </form>
      </section>
    </div>
  )
}

