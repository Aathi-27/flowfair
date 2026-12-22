import { useCallback, useEffect, useState } from 'react'
import { api, litres, rupees, shortTime } from '../api'

export default function Owner({ me, onSignIn }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    try {
      setData(await api('/owner/summary'))
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    if (me?.role !== 'owner') return
    load()
    const id = setInterval(load, 2000)
    return () => clearInterval(id)
  }, [me, load])

  async function fault(pumpId, kind) {
    setBusy(true)
    setError('')
    try {
      await api(`/owner/pumps/${pumpId}/fault`, { method: 'POST', body: { kind, after_seconds: 5 } })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!me || me.role !== 'owner') {
    return (
      <div className="panel">
        <h2>Owner dashboard</h2>
        <p className="muted">Sign in as the pump owner to see litres, revenue and faults per pump.</p>
        <button className="primary" onClick={onSignIn}>
          Sign in as Selvaraj M
        </button>
      </div>
    )
  }

  if (!data) return <div className="panel muted">Loading dashboard...</div>

  const totals = data.totals

  return (
    <div className="owner">
      <div className="panel-head">
        <div>
          <h2>Owner dashboard</h2>
          <p className="muted">{me.name} · {data.pumps.length} pumps on the account</p>
        </div>
        <span className="pill live">live</span>
      </div>

      {error ? <div className="banner error">{error}</div> : null}

      <div className="tiles">
        <Tile label="Litres settled" value={`${litres(totals.litres)} L`} />
        <Tile label="Revenue" value={rupees(totals.revenue_paise)} />
        <Tile label="Sessions" value={totals.sessions} />
        <Tile label="Faults tripped" value={totals.faults} tone={totals.faults ? 'warn' : ''} />
      </div>

      <div className="two-col">
        <div className="panel">
          <h3>Pumps</h3>
          {data.pumps.map((p) => {
            const active = data.active_sessions.find((s) => s.pump.id === p.id)
            return (
              <div key={p.id} className="pump-row">
                <div className="pump-title">
                  <strong>{p.name}</strong>
                  <span className={p.status === 'idle' ? 'pill idle' : 'pill running'}>{p.status}</span>
                </div>
                <span className="muted">
                  {p.village} · {rupees(p.rate_paise_per_litre)}/L · {p.flow_lpm} L/min
                </span>
                {active ? (
                  <div className="active-strip">
                    <span>
                      {active.farmer.name} · {litres(active.delivered_litres)} L of {active.requested_litres} L
                    </span>
                    <span>{rupees(active.charge_so_far_paise)} so far</span>
                  </div>
                ) : (
                  <span className="muted small">No session running</span>
                )}
                <div className="fault-row">
                  <button className="chip" onClick={() => fault(p.id, 'dry_run')} disabled={!active || busy}>
                    Trip a dry run
                  </button>
                  <button className="chip" onClick={() => fault(p.id, 'weak_flow')} disabled={!active || busy}>
                    Weak flow
                  </button>
                </div>
              </div>
            )
          })}
        </div>

        <div className="panel">
          <h3>Recent receipts</h3>
          {data.recent_receipts.length === 0 ? (
            <p className="muted">No settled sessions yet.</p>
          ) : (
            <table className="table-compact">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Delivered</th>
                  <th>Charged</th>
                  <th>Ended</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_receipts.map((r) => (
                  <tr key={r.id}>
                    <td>{r.session_id}</td>
                    <td>{litres(r.delivered_litres)} L</td>
                    <td>{rupees(r.charged_paise)}</td>
                    <td>
                      {r.end_reason}
                      {r.fault_code ? ` · ${r.fault_code.replace('_', ' ')}` : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          <h3 className="spaced">Test-credit ledger</h3>
          <ul className="ledger">
            {data.ledger.map((entry) => (
              <li key={entry.id}>
                <span className={`kind ${entry.kind}`}>{entry.kind}</span>
                <span>{entry.note}</span>
                <span className={entry.kind === 'charge' ? 'muted' : entry.amount_paise < 0 ? 'neg' : 'pos'}>
                  {entry.kind === 'charge'
                    ? 'billed'
                    : `${entry.amount_paise < 0 ? '-' : '+'}${rupees(Math.abs(entry.amount_paise))}`}
                </span>
                <span className="muted">{shortTime(entry.at)}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}

function Tile({ label, value, tone = '' }) {
  return (
    <div className={`tile ${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}
