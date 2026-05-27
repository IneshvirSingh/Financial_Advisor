import React, { useState } from 'react'

export default function QueryForm({ onQuery, onAnalyze, loading }) {
  const [mode, setMode] = useState('text') // 'text' or 'form'
  const [query, setQuery] = useState('')

  // Structured form fields
  const [loanAmount, setLoanAmount] = useState('')
  const [interestRate, setInterestRate] = useState('')
  const [tenureYears, setTenureYears] = useState('')
  const [loanType, setLoanType] = useState('other')

  const handleTextSubmit = (e) => {
    e.preventDefault()
    if (!query.trim() || loading) return
    onQuery(query.trim())
  }

  const handleFormSubmit = (e) => {
    e.preventDefault()
    if (!loanAmount || !interestRate || !tenureYears || loading) return
    onAnalyze(
      parseFloat(loanAmount),
      parseFloat(interestRate),
      parseInt(tenureYears),
      loanType
    )
  }

  return (
    <div className="card" style={{ marginBottom: 24 }}>
      {/* Mode tabs */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 20 }}>
        <button
          className={mode === 'text' ? 'btn btn-primary' : 'btn btn-secondary'}
          onClick={() => setMode('text')}
          type="button"
          style={{ fontSize: '0.85rem', padding: '8px 18px' }}
        >
          💬 Ask in your words
        </button>
        <button
          className={mode === 'form' ? 'btn btn-primary' : 'btn btn-secondary'}
          onClick={() => setMode('form')}
          type="button"
          style={{ fontSize: '0.85rem', padding: '8px 18px' }}
        >
          📋 Fill in details
        </button>
      </div>

      {mode === 'text' ? (
        <form onSubmit={handleTextSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="query-input">What financial decision are you thinking about?</label>
            <textarea
              id="query-input"
              className="form-textarea"
              placeholder="e.g. Should I take a 15 lakh home loan at 8.5% for 10 years? My salary is 65,000 per month."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              rows={3}
            />
            <p className="form-hint">
              Include as much detail as you can: loan amount, interest rate, tenure, your income. The more you share, the better advice we can give.
            </p>
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading || !query.trim()}>
            {loading ? 'Analyzing...' : 'Get advice'}
          </button>
        </form>
      ) : (
        <form onSubmit={handleFormSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label" htmlFor="loan-amount">Loan amount (₹)</label>
              <input
                id="loan-amount"
                type="number"
                className="form-input"
                placeholder="e.g. 1500000"
                value={loanAmount}
                onChange={(e) => setLoanAmount(e.target.value)}
              />
              <p className="form-hint">Enter the full amount (e.g. 15 lakhs = 1500000)</p>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="interest-rate">Interest rate (%)</label>
              <input
                id="interest-rate"
                type="number"
                step="0.01"
                className="form-input"
                placeholder="e.g. 8.5"
                value={interestRate}
                onChange={(e) => setInterestRate(e.target.value)}
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label" htmlFor="tenure">Tenure (years)</label>
              <input
                id="tenure"
                type="number"
                className="form-input"
                placeholder="e.g. 10"
                value={tenureYears}
                onChange={(e) => setTenureYears(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="loan-type">Loan type</label>
              <select
                id="loan-type"
                className="form-select"
                value={loanType}
                onChange={(e) => setLoanType(e.target.value)}
              >
                <option value="home">Home loan</option>
                <option value="personal">Personal loan</option>
                <option value="car">Car loan</option>
                <option value="education">Education loan</option>
                <option value="business">Business loan</option>
                <option value="other">Other</option>
              </select>
            </div>
          </div>

          <button type="submit" className="btn btn-primary" disabled={loading || !loanAmount || !interestRate || !tenureYears}>
            {loading ? 'Analyzing...' : 'Analyze this loan'}
          </button>
        </form>
      )}
    </div>
  )
}
