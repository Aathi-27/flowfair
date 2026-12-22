import { useEffect, useRef, useState } from 'react'
import QRCode from 'qrcode'
import { api, litres, rupees, shortTime } from '../api'

export default function SessionView({ session, onFinished, onReset }) {
  const [live, setLive] = useState(session)
  const [token, setToken] = useState(session.token || '')
  const [qr, setQr] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [events, setEvents] = useState([])
  const pollRef = useRef(null)

  const active = live.status === 'pending' || live.status === 'running' || live.status === 'stopping'

  useEffect(() => {
    if (!active) {
      if (pollRef.current) clearInterval(pollRef.current)
      return
    }
    pollRef.current = setInterval(async () => {
      try {
        const fresh = await api(`/sessions/${live.id}`)
        setLive(fresh)
        onFinished(fresh)
        if (fresh.status === 'running' || fresh.status === 'settled') {
          const rows = await api(`/sessions/${live.id}/events?limit=6`)
          setEvents(rows)
        }
      } catch (err) {
        setError(err.message)
      }
    }, 1000)
    return () => clearInterval(pollRef.current)
  }, [live.id, active])

  useEffect(() => {
    if (!token) return
    const payload = `flowfair://unlock?session=${live.id}&token=${token}`
    QRCode.toDataURL(payload, { margin: 1, width: 220, color: { dark: '#0d3b3a', light: '#ffffff' } })
      .then(setQr)
      .catch(() => setQr(''))
  }, [token, live.id])

  async function unlock() {
    setBusy(true)
    setError('')
    try {
      const started = await api(`/sessions/${live.id}/unlock`, { method: 'POST', body: { token } })
      setLive(started)
      onFinished(started)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function stop() {
    setBusy(true)
    try {
      const stopped = await api(`/sessions/${live.id}/stop`, { method: 'POST' })
      setLive(stopped)
      onFinished(stopped)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    setBusy(true)
    try {
      const cancelled = await api(`/sessions/${live.id}/cancel`, { method: 'POST' })
      setLive(cancelled)
      onFinished(cancelled)
      onReset()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const receipt = live.receipt

  return (
    <div className="session">
      <div className="panel-head">
        <div>
          <h2>
            {live.pump.name} · session #{live.id}
          </h2>
          <p className="muted">
            {live.status === 'pending' && 'Credit held. Scan the token at the pump to start the motor.'}
            {live.status === 'running' && 'Metering. The bill is being built from the litres counted.'}
            {live.status === 'stopping' && 'Stopping the pump and settling...'}
            {live.status === 'settled' && 'Settled on delivered litres. Receipt below.'}
            {live.status === 'cancelled' && 'Booking cancelled, credit released in full.'}
          </p>
        </div>
        <span className={`pill ${live.status}`}>{live.status}</span>
      </div>

      {error ? <div className="banner error">{error}</div> : null}

      <div className="two-col">
        <div className="panel meter-panel">
          <div className="meter-big">
            <span className="value">{litres(live.delivered_litres)}</span>
            <span className="unit">litres delivered</span>
          </div>
          <div className="bar">
            <span style={{ width: `${Math.min(live.progress_pct, 100)}%` }} />
          </div>
          <div className="meter-row">
            <span>
              of {live.requested_litres} L booked · {live.progress_pct}%
            </span>
            <span>{live.elapsed_s ? `${Math.round(live.elapsed_s)} s elapsed` : 'not started'}</span>
          </div>

          <dl className="summary compact">
            <div>
              <dt>Rate</dt>
              <dd>{rupees(live.rate_paise_per_litre)} / L</dd>
            </div>
            <div>
              <dt>Credit held</dt>
              <dd>{rupees(live.hold_paise)}</dd>
            </div>
            <div>
              <dt>Charge so far</dt>
              <dd className="strong">{rupees(live.charge_so_far_paise)}</dd>
            </div>
            <div>
              <dt>Flow</dt>
              <dd>{live.status === 'running' ? `${live.flow_lpm} L/min` : '-'}</dd>
            </div>
          </dl>

          <div className="actions">
            {live.status === 'running' && (
              <button className="danger" onClick={stop} disabled={busy}>
                Stop the pump
              </button>
            )}
            {live.status === 'pending' && (
              <button className="ghost" onClick={cancel} disabled={busy}>
                Cancel booking
              </button>
            )}
            {(live.status === 'settled' || live.status === 'cancelled') && (
              <button className="primary" onClick={onReset}>
                Book another session
              </button>
            )}
          </div>
        </div>

        <div className="panel">
          {live.status === 'pending' ? (
            <>
              <h3>Pump token</h3>
              <p className="muted">
                One-time code for this session. It unlocks this pump only, once, and expires at{' '}
                {shortTime(live.token_expires_at)}.
              </p>
              <div className="qr-wrap">
                {qr ? <img src={qr} alt="Pump unlock QR code" /> : <div className="qr-fallback">...</div>}
                <div className="token-code">{token}</div>
              </div>
              <button className="primary wide" onClick={unlock} disabled={busy || !token}>
                Simulate the scan at the pump
              </button>
              <p className="fine">
                On a real install the controller scans this code and posts it to the API. Here the button stands
                in for the scanner.
              </p>
            </>
          ) : (
            <>
              <h3>Telemetry</h3>
              <p className="muted">Every reading carries an event id. A duplicate delivery is ignored, so no litre is counted twice.</p>
              <ul className="events">
                {events.length === 0 ? <li className="muted">Waiting for the first reading...</li> : null}
                {events.map((e) => (
                  <li key={e.event_id}>
                    <code>{e.event_id}</code>
                    <span>{litres(e.litres)} L</span>
                    <span className="muted">{e.flow_lpm} L/min</span>
                    <span className="muted">{shortTime(e.at)}</span>
                  </li>
                ))}
              </ul>
              {receipt ? <Receipt receipt={receipt} pump={live.pump} /> : null}
            </>
          )}
        </div>
      </div>
    </div>
  )
}

function Receipt({ receipt, pump }) {
  return (
    <div className="receipt">
      <div className="receipt-head">
        <h4>Receipt</h4>
        <span className="muted">#{receipt.id}</span>
      </div>
      <dl>
        <div>
          <dt>Water delivered</dt>
          <dd>{litres(receipt.delivered_litres)} L</dd>
        </div>
        <div>
          <dt>Booked</dt>
          <dd>{receipt.requested_litres} L</dd>
        </div>
        <div>
          <dt>Rate</dt>
          <dd>{rupees(receipt.rate_paise_per_litre)} / L</dd>
        </div>
        <div>
          <dt>Held</dt>
          <dd>{rupees(receipt.hold_paise)}</dd>
        </div>
        <div className="total">
          <dt>Charged</dt>
          <dd>{rupees(receipt.charged_paise)}</dd>
        </div>
        <div>
          <dt>Returned</dt>
          <dd>{rupees(receipt.refunded_paise)}</dd>
        </div>
        <div>
          <dt>Ended</dt>
          <dd>
            {receipt.end_reason}
            {receipt.fault_code ? ` · ${receipt.fault_code.replace('_', ' ')}` : ''}
          </dd>
        </div>
      </dl>
      <p className="fine">
        {pump.name} · {pump.village}
      </p>
    </div>
  )
}
