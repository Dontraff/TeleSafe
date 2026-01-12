import { useEffect, useState } from 'react'
import { api } from './lib/api'
import Dashboard from './components/Dashboard'
import LoadingScreen from './components/LoadingScreen'

declare global {
  interface Window {
    Telegram?: {
      WebApp: {
        initData: string
        initDataUnsafe: any
        ready: () => void
        expand: () => void
      }
    }
  }
}

function App() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const init = async () => {
      try {
        if (window.Telegram?.WebApp) {
          window.Telegram.WebApp.ready()
          window.Telegram.WebApp.expand()
          const initData = window.Telegram.WebApp.initData
          if (initData) {
            await api.authenticate(initData)
          }
        }
        setLoading(false)
      } catch (err: any) {
        console.error('Init error:', err)
        setError(err.message || 'Ошибка инициализации')
        setTimeout(() => setLoading(false), 2000)
      }
    }
    init()
  }, [])

  if (loading) {
    return <LoadingScreen />
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center p-4">
          <p className="text-red-600 mb-2">Ошибка: {error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-blue-500 text-white rounded"
          >
            Перезагрузить
          </button>
        </div>
      </div>
    )
  }

  return <Dashboard />
}

export default App

