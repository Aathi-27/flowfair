import { useEffect, useMemo, useState } from 'react'
import { api, litres, rupees } from '../api'
import SessionView from './Session'

export default function Farmer({ me, farmers, onSignIn }) {
  const [pumps, setPumps] = useState([])
  const [pumpId, setPumpId] = useState(null)
  const [amount, setAmount] = useState(100)
  const [session, setSession] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [wallet, setWallet] = useState(me?.wallet_paise ?? 0)

  useEffect(() => {
    api('/pumps').then((rows) => {
      setPumps(rows)
      const free = rows.find((p) => p.status === 'idle')
      setPumpId(free ? free.id : rows[0]?.id ?? null)
    })
  }, [])

  useEffect(() => {
    if (me) setWallet(me.wallet_paise)
  }, [me])

  const pump = useMemo(() => pumps.find((p) => p.id === pumpId), [pumps, pumpId])
  const hold = pump ? Math.round(amount * pump.rate_paise_per_litre) : 0

  async function book() {
    setError('')
    setBusy(true)
    try {
      const created = await api('/sessions', { method: 'POST', body: { pump_id: pumpId, litres: amount } })
      setSession(created)
      setWallet(created.wallet_paise)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!me || me.role !== 'farmer') {
    return (
      <div className="panel">
        <h2>Sign in to book water</h2>
        <p className="muted">Pick a demo farmer account. There is no password in the prototype.</p>
        <div className="account-grid">
          {farmers.map((f) => (
            <button key={f.id} className="account-card" onClick={() => onSignIn(f)}>
              <strong>{f.name}</strong>
              <span>{f.village}</span>
              <em>{rupees(f.wallet_paise)} test credit</em>
            </button>
          ))}
        </div>
      </div>
    )
  }

  if (session) {
    return (
      <SessionView
        session={session}
        onFinished={(updated) => {
          setSession(updated)
          if (updated.status === 'settled') {
            api('/me').then((fresh) => setWallet(fresh.wallet_paise))
          }
        }}
        onReset={() => setSession(null)}
      />
    )
  }

  return (
    <div className="farmer">
      <div className="panel-head">
        <div>
          <h2>Book water</h2>
          <p className="muted">
            Signed in as {me.name} · test credit {rupees(wallet)}
          </p>
        </div>
      </div>

      <div className="two-col">
        <div className="panel">
          <h3>1. Pick a pump</h3>
          <div className="pump-list">
            {pumps.map((p) => (
              <button
                key={p.id}
                className={p.id === pumpId ? 'pump-card selected' : 'pump-card'}
                onClick={() => setPumpId(p.id)}
                disabled={p.status !== 'idle'}
              >
                <div className="pump-title">
                  <strong>{p.name}</strong>
                  <span className={p.status === 'idle' ? 'pill idle' : 'pill busy'}>{p.status}</span>
                </div>
                <span className="muted">{p.village}</span>
                <div className="pump-facts">
                  <span>{rupees(p.rate_paise_per_litre)} / L</span>
                  <span>{p.flow_lpm} L/min</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="panel">
          <h3>2. How much water</h3>
          <div className="amount">
            <span className="amount-value">{amount}</span>
            <span className="amount-unit">litres</span>
          </div>
          <input
            type="range"
            min="20"
            max="500"
            step="10"
            value={amount}
            onChange={(e) => setAmount(Number(e.target.value))}
          />
          <div className="quick-row">
            {[50, 100, 200, 400].map((v) => (
              <button key={v} className={v === amount ? 'chip active' : 'chip'} onClick={() => setAmount(v)}>
                {v} L
              </button>
            ))}
          </div>

          <dl className="summary">
            <div>
              <dt>Rate</dt>
              <dd>{pump ? `${rupees(pump.rate_paise_per_litre)} per litre` : '-'}</dd>
            </div>
            <div>
              <dt>Credit held now</dt>
              <dd>{rupees(hold)}</dd>
            </div>
            <div>
              <dt>Estimated run time</dt>
              <dd>{pump ? `${Math.round(amount / pump.flow_lpm)} min` : '-'}</dd>
            </div>
            <div>
              <dt>You pay</dt>
              <dd className="strong">only for litres delivered</dd>
            </div>
          </dl>

          {error ? <div className="banner error">{error}</div> : null}

          <button className="primary wide" onClick={book} disabled={!pump || busy || pump.status !== 'idle'}>
            {busy ? 'Holding credit...' : `Authorise ${rupees(hold)} and get pump token`}
          </button>
          <p className="fine">
            Unused credit is returned the moment the session settles. A dry run or a weak flow costs only what
            the meter counted.
          </p>
        </div>
      </div>
    </div>
  )
}
