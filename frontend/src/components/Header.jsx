import React from 'react'

export default function Header({ backendOnline }) {
  // Friendly time-based greeting
  const getGreeting = () => {
    const hour = new Date().getHours()
    if (hour < 12) return 'Good morning'
    if (hour < 17) return 'Good afternoon'
    return 'Good evening'
  }

  return (
    <header className="header">
      <div className="header__icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <line x1="12" y1="1" x2="12" y2="23" />
          <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
        </svg>
      </div>
      <h1 className="header__title">{getGreeting()}!</h1>
      <p className="header__subtitle">
        Your personal financial advisor. Ask about loans, EMIs, or spending,
        and get clear, honest guidance you can act on.
      </p>

      <div className="header__health">
        <span className={`health-dot ${backendOnline === true ? 'online' : backendOnline === false ? 'offline' : ''}`} />
        <span>
          {backendOnline === true ? 'System ready' : backendOnline === false ? 'Backend offline' : 'Connecting...'}
        </span>
      </div>
    </header>
  )
}
