import React from 'react'

const DEMO_QUERIES = [
  'Should I take a 15 lakh home loan at 8.5% for 10 years? My income is 65000/month.',
  'Is a 5 lakh personal loan at 14% for 3 years a good idea? I earn 40K per month.',
  'I want a car loan of 4 lakhs at 9% for 5 years. My salary is 45000.',
]

export default function DemoScenarios({ onSelect }) {
  return (
    <div className="demo-section">
      <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 8 }}>
        Try one of these to get started:
      </p>
      <div className="demo-chips">
        {DEMO_QUERIES.map((q, i) => (
          <button key={i} className="demo-chip" onClick={() => onSelect(q)}>
            {q.length > 60 ? q.slice(0, 57) + '...' : q}
          </button>
        ))}
      </div>
    </div>
  )
}
