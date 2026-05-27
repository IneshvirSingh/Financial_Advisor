import React, { useState } from 'react'

export default function UserProfile({ profile, onChange }) {
  const [isOpen, setIsOpen] = useState(false)

  const update = (field, value) => {
    onChange({ ...profile, [field]: value })
  }

  return (
    <div className="profile-section">
      <button className="profile-toggle" onClick={() => setIsOpen(!isOpen)}>
        <span className="profile-toggle__icon">👤</span>
        <span>
          {profile.monthly_income
            ? `Income: ₹${Number(profile.monthly_income).toLocaleString('en-IN')}/month`
            : 'Tell us about yourself (optional, helps with better advice)'}
        </span>
        <span className={`profile-toggle__arrow ${isOpen ? 'open' : ''}`}>▾</span>
      </button>

      {isOpen && (
        <div className="profile-content">
          <div className="form-row">
            <div className="form-group">
              <label className="form-label" htmlFor="profile-income">Monthly income (₹)</label>
              <input
                id="profile-income"
                type="number"
                className="form-input"
                placeholder="e.g. 75000"
                value={profile.monthly_income}
                onChange={(e) => update('monthly_income', e.target.value)}
              />
              <p className="form-hint">Your take-home salary per month</p>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="profile-risk">Risk appetite</label>
              <select
                id="profile-risk"
                className="form-select"
                value={profile.risk_appetite}
                onChange={(e) => update('risk_appetite', e.target.value)}
              >
                <option value="conservative">Conservative (play it safe)</option>
                <option value="moderate">Moderate (balanced approach)</option>
                <option value="aggressive">Aggressive (higher risk OK)</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label" htmlFor="profile-emis">Existing monthly EMIs (₹)</label>
              <input
                id="profile-emis"
                type="number"
                className="form-input"
                placeholder="e.g. 12000"
                value={profile.existing_emis}
                onChange={(e) => update('existing_emis', e.target.value)}
              />
              <p className="form-hint">Total of all your current loan EMIs</p>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="profile-age">Age</label>
              <input
                id="profile-age"
                type="number"
                className="form-input"
                placeholder="e.g. 30"
                value={profile.age}
                onChange={(e) => update('age', e.target.value)}
              />
              <p className="form-hint">Helps with tenure recommendations</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
