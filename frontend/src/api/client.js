const API_BASE = '/api';

/**
 * Send a natural language financial query.
 */
export async function queryFinancial(query, userProfile = null) {
  const body = { query };
  if (userProfile) {
    body.user_profile = userProfile;
  }

  const response = await fetch(`${API_BASE}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Server error' }));
    throw new Error(error.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}

/**
 * Analyze structured loan parameters.
 */
export async function analyzeLoan(loanAmount, interestRate, tenureYears, loanType = 'other', userProfile = null) {
  const body = {
    loan_amount: loanAmount,
    interest_rate: interestRate,
    tenure_years: tenureYears,
    loan_type: loanType,
  };
  if (userProfile) {
    body.user_profile = userProfile;
  }

  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Server error' }));
    throw new Error(error.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}

/**
 * Run what-if analysis with custom rate/tenure variations.
 */
export async function whatIfAnalysis(loanAmount, interestRate, tenureYears, alternateRates = null, alternateTenures = null, loanType = 'other', userProfile = null) {
  const body = {
    loan_amount: loanAmount,
    interest_rate: interestRate,
    tenure_years: tenureYears,
    loan_type: loanType,
  };
  if (alternateRates) body.alternate_rates = alternateRates;
  if (alternateTenures) body.alternate_tenures = alternateTenures;
  if (userProfile) body.user_profile = userProfile;

  const response = await fetch(`${API_BASE}/what-if`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Server error' }));
    throw new Error(error.detail || `Request failed with status ${response.status}`);
  }

  return response.json();
}

/**
 * Check backend health.
 */
export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) throw new Error('Backend unavailable');
  return response.json();
}
