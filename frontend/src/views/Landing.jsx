export default function Landing({ users, onStartFarmer, onStartOwner }) {
  const farmers = users.filter((u) => u.role === 'farmer').length
  return (
    <div className="landing">
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Smartify the physical world</p>
          <h1>Pay for the water that arrives.</h1>
          <p className="lede">
            A shared irrigation pump bills by the owner's hour. A weak bore or a dry run costs the same as a
            full flow. FlowFair retrofits the pump with a litre meter and a one-time pump token, then settles
            the bill on the litres the meter actually counted.
          </p>
          <div className="hero-actions">
            <button className="primary" onClick={onStartFarmer} disabled={!farmers}>
              {farmers ? 'Open the farmer app' : 'Loading demo accounts...'}
            </button>
            <button className="secondary" onClick={onStartOwner}>
              Owner dashboard
            </button>
          </div>
          <p className="hero-note">
            Demo accounts are seeded: {farmers} farmers with test credit and one pump owner. No passwords, no hardware.
          </p>
        </div>

        <div className="hero-card">
          <div className="meter">
            <div className="meter-head">
              <span>Session #1 · Borewell 1</span>
              <span className="pill live">running</span>
            </div>
            <div className="meter-value">
              21.42 <small>L</small>
            </div>
            <div className="meter-sub">counted at the meter, billed on this number</div>
            <div className="bar">
              <span style={{ width: '43%' }} />
            </div>
            <dl className="meter-grid">
              <div>
                <dt>Rate</dt>
                <dd>Rs 0.45 / L</dd>
              </div>
              <div>
                <dt>Held</dt>
                <dd>Rs 45.00</dd>
              </div>
              <div>
                <dt>Charge so far</dt>
                <dd>Rs 9.64</dd>
              </div>
              <div>
                <dt>Flow</dt>
                <dd>42 L/min</dd>
              </div>
            </dl>
          </div>
        </div>
      </section>

      <section className="steps">
        <article>
          <span className="step-no">1</span>
          <h3>Book litres, not hours</h3>
          <p>The farmer picks a pump and a quantity. The credit for those litres is held on the ledger before anything starts.</p>
        </article>
        <article>
          <span className="step-no">2</span>
          <h3>Unlock with a one-time token</h3>
          <p>A QR token unlocks that pump for that session only. One pump, one farmer, one token, ten minutes to use it.</p>
        </article>
        <article>
          <span className="step-no">3</span>
          <h3>Settle on litres delivered</h3>
          <p>The controller counts litres and sends telemetry with an event id. The API settles on committed litres and refunds the unused hold.</p>
        </article>
      </section>

      <section className="compare">
        <h2>What changes for the farmer</h2>
        <div className="table">
          <div className="row head">
            <span>Event</span>
            <span>Hourly rental today</span>
            <span>FlowFair</span>
          </div>
          <div className="row">
            <span>Billing basis</span>
            <span>The owner's clock</span>
            <span>Litres counted at the meter</span>
          </div>
          <div className="row">
            <span>Weak flow</span>
            <span>Bills the same as a full flow</span>
            <span>Bills only what was delivered</span>
          </div>
          <div className="row">
            <span>Dry run</span>
            <span>Pump burns, owner absorbs it</span>
            <span>Pump trips, partial charge only</span>
          </div>
          <div className="row">
            <span>Two farmers, one pump</span>
            <span>Whoever gets there first</span>
            <span>Session lock, one at a time</span>
          </div>
        </div>
      </section>
    </div>
  )
}
