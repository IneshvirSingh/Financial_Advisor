import React from 'react'

const messages = [
  'Crunching the numbers...',
  'Looking through our financial knowledge base...',
  'Analyzing your scenario...',
  'Putting together your recommendation...',
]

export default function LoadingSpinner() {
  const [msgIndex, setMsgIndex] = React.useState(0)

  React.useEffect(() => {
    const timer = setInterval(() => {
      setMsgIndex((prev) => (prev + 1) % messages.length)
    }, 2000)
    return () => clearInterval(timer)
  }, [])

  return (
    <div className="loading-container">
      <div className="spinner" />
      <p className="loading-text">{messages[msgIndex]}</p>
    </div>
  )
}
