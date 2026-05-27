import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts'

function formatINR(amount) {
  if (amount >= 100000) return `${(amount / 100000).toFixed(1)}L`
  if (amount >= 1000) return `${(amount / 1000).toFixed(0)}K`
  return `${amount}`
}

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div style={{
        background: '#fff',
        border: '1px solid #E8E4DD',
        borderRadius: 8,
        padding: '10px 14px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
        fontSize: '0.85rem',
      }}>
        <p style={{ fontWeight: 600, marginBottom: 4 }}>Year {label}</p>
        {payload.map((p, i) => (
          <p key={i} style={{ color: p.color, marginBottom: 2 }}>
            {p.name}: ₹{formatINR(p.value)}
          </p>
        ))}
      </div>
    )
  }
  return null
}

export default function YearlyBreakdownChart({ data }) {
  // Limit to first 20 years for readability
  const chartData = data.slice(0, 20).map(d => ({
    year: d.year,
    'Principal Paid': d.principal_paid,
    'Interest Paid': d.interest_paid,
  }))

  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E8E4DD" />
          <XAxis
            dataKey="year"
            tick={{ fontSize: 12, fill: '#8A8A87' }}
            tickFormatter={(v) => `Y${v}`}
          />
          <YAxis
            tick={{ fontSize: 12, fill: '#8A8A87' }}
            tickFormatter={(v) => `₹${formatINR(v)}`}
            width={60}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            iconType="circle"
            formatter={(value) => <span style={{ color: '#5A5A57', fontSize: '0.82rem' }}>{value}</span>}
          />
          <Bar dataKey="Principal Paid" stackId="a" fill="#1B8C78" radius={[0, 0, 0, 0]} />
          <Bar dataKey="Interest Paid" stackId="a" fill="#D4943A" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
