import React, { useState, useEffect } from 'react'
import { queryFinancial, analyzeLoan, checkHealth } from './api/client.js'
import Header from './components/Header.jsx'
import UserProfile from './components/UserProfile.jsx'
import QueryForm from './components/QueryForm.jsx'
import DemoScenarios from './components/DemoScenarios.jsx'
import ResultsDashboard from './components/ResultsDashboard.jsx'
import LoadingSpinner from './components/LoadingSpinner.jsx'

export default function App() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [backendOnline, setBackendOnline] = useState(null)

  // User profile state
  const [profile, setProfile] = useState({
    monthly_income: '',
    risk_appetite: 'moderate',
    existing_emis: '',
    age: '',
  })

  // Health check
  useEffect(() => {
    checkHealth()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false))
  }, [])

  const buildProfilePayload = () => {
    const payload = { risk_appetite: profile.risk_appetite }
    if (profile.monthly_income) payload.monthly_income = parseFloat(profile.monthly_income)
    if (profile.existing_emis) payload.existing_emis = parseFloat(profile.existing_emis)
    if (profile.age) payload.age = parseInt(profile.age)
    return payload
  }

  const handleQuery = async (query) => {
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const res = await queryFinancial(query, buildProfilePayload())
      setResult(res)
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleAnalyze = async (loanAmount, interestRate, tenureYears, loanType) => {
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const res = await analyzeLoan(loanAmount, interestRate, tenureYears, loanType, buildProfilePayload())
      setResult(res)
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleDemoClick = (query) => {
    handleQuery(query)
  }

  return (
    <div className="app-container">
      <Header backendOnline={backendOnline} />

      <UserProfile profile={profile} onChange={setProfile} />

      <DemoScenarios onSelect={handleDemoClick} />

      <QueryForm onQuery={handleQuery} onAnalyze={handleAnalyze} loading={loading} />

      {error && (
        <div className="error-banner">
          <span>⚠</span>
          <span>{error}</span>
        </div>
      )}

      {loading && <LoadingSpinner />}

      {result && !loading && <ResultsDashboard result={result} />}
    </div>
  )
}
