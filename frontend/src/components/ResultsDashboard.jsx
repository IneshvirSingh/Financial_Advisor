import React from 'react'
import EMIBreakdownChart from './EMIBreakdownChart.jsx'
import YearlyBreakdownChart from './YearlyBreakdownChart.jsx'

function formatINR(amount) {
  if (amount >= 10000000) return `₹${(amount / 10000000).toFixed(2)} Cr`
  if (amount >= 100000) return `₹${(amount / 100000).toFixed(1)} L`
  return `₹${amount.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
}

const DECISION_META = {
  BEST:     { icon: '🏆', tagline: 'Go for it!', color: 'best' },
  GOOD:     { icon: '✅', tagline: 'Strong option', color: 'good' },
  CONSIDER: { icon: '⚡', tagline: 'Better alternatives available', color: 'consider' },
  RISKY:    { icon: '⚠️', tagline: 'Reconsider this decision', color: 'risky' },
  BAD:      { icon: '🔴', tagline: 'Financially stressful', color: 'bad' },
  'VERY BAD': { icon: '🛑', tagline: 'Avoid this loan', color: 'verybad' },
}

function ScoreMeter({ score }) {
  const getColor = (s) => {
    if (s >= 90) return '#0d9668'
    if (s >= 75) return '#1B8C78'
    if (s >= 60) return '#b8860b'
    if (s >= 40) return '#d4943a'
    if (s >= 20) return '#c0392b'
    return '#8b0000'
  }
  const pct = Math.min(100, Math.max(0, score))
  const color = getColor(score)
  return (
    <div style={{ marginBottom: 20 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
        <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>Decision Score</span>
        <span style={{ fontSize: '1.2rem', fontWeight: 700, color }}>{score}/100</span>
      </div>
      <div style={{ width: '100%', height: 12, background: '#e8e4dd', borderRadius: 6, overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 6, transition: 'width 0.6s ease' }} />
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 4, fontSize: '0.72rem', color: 'var(--text-muted)' }}>
        <span>Very Bad</span><span>Bad</span><span>Risky</span><span>Consider</span><span>Good</span><span>Best</span>
      </div>
    </div>
  )
}

function ScoreBreakdown({ breakdown }) {
  if (!breakdown) return null
  const items = [
    { key: 'emi_to_income', label: 'EMI/Income Ratio', weight: '35%' },
    { key: 'interest_burden', label: 'Interest Burden', weight: '20%' },
    { key: 'rate_competitiveness', label: 'Rate Competitiveness', weight: '15%' },
    { key: 'tenure_risk', label: 'Tenure Risk', weight: '10%' },
    { key: 'rag_rule_score', label: 'RAG Rule Analysis', weight: '20%' },
  ]
  return (
    <div style={{ marginTop: 16 }}>
      {items.map(({ key, label, weight }) => {
        const val = breakdown[key]
        if (val === undefined) return null
        const score = val.score !== undefined ? val.score : val
        const maxScore = val.max !== undefined ? val.max : (key === 'emi_to_income' ? 35 : key === 'interest_burden' ? 20 : key === 'rate_competitiveness' ? 15 : key === 'tenure_risk' ? 10 : 20)
        const pct = maxScore > 0 ? Math.min(100, (score / maxScore) * 100) : 0
        const barColor = pct >= 70 ? '#1B8C78' : pct >= 40 ? '#d4943a' : '#c0392b'
        return (
          <div key={key} style={{ marginBottom: 10 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: 3 }}>
              <span style={{ color: 'var(--text-secondary)' }}>{label} <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>({weight})</span></span>
              <span style={{ fontWeight: 600 }}>{typeof score === 'number' ? score.toFixed(1) : score}/{maxScore}</span>
            </div>
            <div style={{ width: '100%', height: 6, background: '#e8e4dd', borderRadius: 3, overflow: 'hidden' }}>
              <div style={{ width: `${pct}%`, height: '100%', background: barColor, borderRadius: 3, transition: 'width 0.5s ease' }} />
            </div>
            {val.reason && <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 2 }}>{val.reason}</div>}
          </div>
        )
      })}
    </div>
  )
}

function RiskFlags({ flags }) {
  if (!flags || flags.length === 0) return null
  return (
    <div className="card" style={{ marginBottom: 24, borderLeft: '4px solid #c0392b' }}>
      <h3 className="card__title"><span className="card__title-icon">🚩</span>Risk Flags</h3>
      <ul style={{ margin: 0, paddingLeft: 20 }}>
        {flags.map((f, i) => <li key={i} style={{ color: '#c0392b', marginBottom: 6, fontSize: '0.88rem' }}>{f}</li>)}
      </ul>
    </div>
  )
}

function RAGRulesUsed({ rules }) {
  if (!rules || rules.length === 0) return null
  return (
    <div className="card" style={{ marginBottom: 24 }}>
      <h3 className="card__title"><span className="card__title-icon">🧠</span>RAG Rules Applied</h3>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {rules.map((r, i) => (
          <div key={i} style={{ padding: '10px 14px', background: 'var(--bg-secondary)', borderRadius: 8, borderLeft: '3px solid var(--primary)' }}>
            <div style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: 3 }}>{r.matched_rule || r}</div>
            {r.explanation && <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{r.explanation}</div>}
            {r.impact && <div style={{ fontSize: '0.78rem', color: r.impact === 'positive' ? 'var(--good)' : r.impact === 'negative' ? '#c0392b' : 'var(--text-muted)', marginTop: 2 }}>Impact: {r.impact} {r.score_effect !== undefined ? `(${r.score_effect > 0 ? '+' : ''}${r.score_effect.toFixed(1)} pts)` : ''}</div>}
          </div>
        ))}
      </div>
    </div>
  )
}

export default function ResultsDashboard({ result }) {
  const meta = DECISION_META[result.decision] || DECISION_META.CONSIDER
  const emi = result.emi_details
  const aff = result.affordability
  const score = result.decision_score
  const breakdown = result.score_breakdown
  const riskFlags = result.risk_flags || []
  const ragRules = result.rag_rules_used || []

  return (
    <div className="results-section">
      <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: 16 }}>
        We understood: <strong style={{ color: 'var(--text-secondary)' }}>{result.query_understood}</strong>
        {result.cached && <span style={{ marginLeft: 8, fontSize: '0.78rem' }}>(cached result)</span>}
      </p>

      {/* Decision banner */}
      <div className={`decision-banner ${meta.color}`}>
        <div className="decision-banner__left">
          <span className="decision-banner__icon">{meta.icon}</span>
          <div>
            <div className="decision-banner__label">Verdict: {result.decision}</div>
            <div className="decision-banner__tagline">{meta.tagline}</div>
          </div>
        </div>
        <div className="decision-banner__confidence">
          <span className="decision-banner__confidence-value">
            {(result.confidence * 100).toFixed(0)}%
          </span>
          confidence
        </div>
      </div>

      {/* Decision Score Meter */}
      {score !== undefined && score !== null && (
        <div className="card" style={{ marginBottom: 24 }}>
          <ScoreMeter score={score} />
          {breakdown && <ScoreBreakdown breakdown={breakdown} />}
        </div>
      )}

      {/* Risk Flags */}
      <RiskFlags flags={riskFlags} />

      {/* Core stats */}
      {emi && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-card__label">Monthly EMI</div>
            <div className="stat-card__value highlight">{formatINR(emi.monthly_emi)}</div>
            <div className="stat-card__sub">per month for {emi.tenure_years} years</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__label">Total interest</div>
            <div className="stat-card__value">{formatINR(emi.total_interest)}</div>
            <div className="stat-card__sub">extra you pay over the loan</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__label">Total payment</div>
            <div className="stat-card__value">{formatINR(emi.total_payment)}</div>
            <div className="stat-card__sub">principal + interest combined</div>
          </div>
          {aff && (
            <div className="stat-card">
              <div className="stat-card__label">EMI / Income</div>
              <div className="stat-card__value" style={{
                color: aff.emi_to_income_percent < 30 ? 'var(--good)' :
                       aff.emi_to_income_percent < 40 ? '#b8860b' : '#c0392b'
              }}>
                {aff.emi_to_income_percent.toFixed(0)}%
              </div>
              <div className="stat-card__sub">{formatINR(aff.remaining_income)} left after EMI</div>
            </div>
          )}
        </div>
      )}

      {/* Reasoning */}
      <div className="card" style={{ marginBottom: 24 }}>
        <h3 className="card__title"><span className="card__title-icon">💡</span>Our take</h3>
        <div className="reasoning-block">{result.reasoning}</div>
      </div>

      {/* RAG Rules Used */}
      <RAGRulesUsed rules={ragRules} />

      {/* Charts */}
      {emi && (
        <div className="content-grid">
          <div className="card">
            <h3 className="card__title"><span className="card__title-icon">🍩</span>Payment split</h3>
            <EMIBreakdownChart principal={emi.principal} totalInterest={emi.total_interest} />
          </div>
          {result.yearly_breakdown && result.yearly_breakdown.length > 0 && (
            <div className="card">
              <h3 className="card__title"><span className="card__title-icon">📊</span>Year-by-year breakdown</h3>
              <YearlyBreakdownChart data={result.yearly_breakdown} />
            </div>
          )}
        </div>
      )}

      {/* Key factors */}
      {result.key_factors && result.key_factors.length > 0 && (
        <div className="card" style={{ marginBottom: 24 }}>
          <h3 className="card__title"><span className="card__title-icon">🔍</span>Key factors we considered</h3>
          <ul className="factors-list">
            {result.key_factors.map((factor, i) => <li key={i}>{factor}</li>)}
          </ul>
        </div>
      )}

      {/* Explanation */}
      {result.explanation && (
        <div className="card" style={{ marginBottom: 24 }}>
          <h3 className="card__title"><span className="card__title-icon">📝</span>Why this recommendation?</h3>
          <div className="explanation-text">{result.explanation}</div>
        </div>
      )}

      {/* What-if scenarios */}
      {result.what_if_scenarios && result.what_if_scenarios.length > 0 && (
        <div className="card" style={{ marginBottom: 24 }}>
          <h3 className="card__title"><span className="card__title-icon">🔄</span>What if you changed the terms?</h3>
          <div className="whatif-grid">
            {result.what_if_scenarios.slice(0, 8).map((s, i) => (
              <div key={i} className="whatif-card">
                <div className="whatif-card__label">{s.label}</div>
                <div className="whatif-card__emi">{formatINR(s.emi)}</div>
                <div className="whatif-card__interest">Interest: {formatINR(s.total_interest)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Alternatives */}
      {result.alternatives && result.alternatives.length > 0 && (
        <div className="card" style={{ marginBottom: 24 }}>
          <h3 className="card__title"><span className="card__title-icon">💡</span>Alternative options to consider</h3>
          <div style={{ overflowX: 'auto' }}>
            <table className="alternatives-table">
              <thead>
                <tr><th>Option</th><th>EMI</th><th>Total interest</th><th>You save</th></tr>
              </thead>
              <tbody>
                {result.alternatives.map((alt, i) => (
                  <tr key={i}>
                    <td>{alt.description}</td>
                    <td>{formatINR(alt.emi)}</td>
                    <td>{formatINR(alt.total_interest)}</td>
                    <td className="savings-positive">{alt.savings_vs_original > 0 ? formatINR(alt.savings_vs_original) : '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Relevant rules */}
      {result.relevant_rules && result.relevant_rules.length > 0 && (
        <div className="card" style={{ marginBottom: 24 }}>
          <h3 className="card__title"><span className="card__title-icon">📚</span>Relevant financial guidelines</h3>
          <ul className="rules-list">
            {result.relevant_rules.map((rule, i) => <li key={i}>{typeof rule === 'string' ? rule : rule.matched_rule || JSON.stringify(rule)}</li>)}
          </ul>
        </div>
      )}
    </div>
  )
}
