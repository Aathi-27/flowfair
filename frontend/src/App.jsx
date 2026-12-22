import { useEffect, useMemo, useState } from 'react'
import { api, clearSession, getToken, getUser, setSession } from './api'
import Landing from './views/Landing'
import Farmer from './views/Farmer'
import Owner from './views/Owner'

const NAV = [
  { id: 'home', label: 'Overview' },
  { id: 'farmer', label: 'Farmer app' },
  { id: 'owner', label: 'Owner dashboard' },
]

export default function App() {
  const [users, setUsers] = useState([])
  const [me, setMe] = useState(getUser())
  const [view, setView] = useState('home')
  const [bootError, setBootError] = useState('')

  useEffect(() => {
    api('/demo/users', { auth: false })
      .then(setUsers)
      .catch((err) => setBootError(err.message))
  }, [])

  const farmers = useMemo(() => users.filter((u) => u.role === 'farmer'), [users])
  const owner = useMemo(() => users.find((u) => u.role === 'owner'), [users])

  async function signIn(user) {
    if (!user) return
    const res = await api('/auth/demo', { method: 'POST', body: { user_id: user.id }, auth: false })
    setSession(res.token, res.user)
    setMe(res.user)
    setView(res.user.role === 'owner' ? 'owner' : 'farmer')
  }

  function signOut() {
    clearSession()
    setMe(null)
    setView('home')
  }

  async function switchRole(role) {
    if (role === 'owner') {
      await signIn(owner)
    } else {
      await signIn(farmers[0])
    }
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand" onClick={() => setView('home')}>
          <span className="mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22">
              <path
                d="M12 2.5c3.4 4.2 6 7.4 6 10.6a6 6 0 1 1-12 0C6 9.9 8.6 6.7 12 2.5Z"
                fill="currentColor"
                opacity="0.9"
              />
              <path d="M9.2 13.4a2.9 2.9 0 0 0 2.9 2.9" stroke="#0d3b3a" strokeWidth="1.4" fill="none" strokeLinecap="round" />
            </svg>
          </span>
          <span>
            <strong>FlowFair</strong>
            <em>metered irrigation</em>
          </span>
        </div>

        <nav className="nav">
          {NAV.map((item) => (
            <button
              key={item.id}
              className={view === item.id ? 'navlink active' : 'navlink'}
              onClick={() => setView(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="account">
          {me ? (
            <>
              <span className="who">
                {me.name}
                <em>{me.role}</em>
              </span>
              <button className="ghost" onClick={signOut}>
                Switch
              </button>
            </>
          ) : (
            <button className="ghost" onClick={() => switchRole('farmer')} disabled={!farmers.length}>
              Sign in as farmer
            </button>
          )}
        </div>
      </header>

      {bootError ? <div className="banner error">API not reachable: {bootError}</div> : null}

      <main>
        {view === 'home' && (
          <Landing
            users={users}
            onStartFarmer={() => switchRole('farmer')}
            onStartOwner={() => switchRole('owner')}
          />
        )}
        {view === 'farmer' && <Farmer me={me} farmers={farmers} onSignIn={signIn} />}
        {view === 'owner' && <Owner me={me} onSignIn={() => switchRole('owner')} />}
      </main>

      <footer className="footer">
        <span>
          FlowFair · Baloon National Hackathon 2.0 · Round 2 prototype · Aathithya Arasu S
        </span>
        <span className="disclosure">
          Simulated: the pump, flow sensor and faults are software. Payments run on a test-credit ledger, no real money moves.
        </span>
      </footer>
    </div>
  )
}
