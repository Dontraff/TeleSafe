import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { AlertCircle, CheckCircle, XCircle } from 'lucide-react'

export default function AiStatusBanner() {
  const [status, setStatus] = useState<any>(null)

  useEffect(() => {
    loadStatus()
  }, [])

  const loadStatus = async () => {
    try {
      const data = await api.getAIStatus()
      setStatus(data)
    } catch (err) {
      console.error('Failed to load AI status:', err)
    }
  }

  if (!status) return null

  if (status.available && status.client_ready) {
    return (
      <div className="bg-green-50 border-l-4 border-green-500 p-3 mx-4 mt-2">
        <div className="flex items-center">
          <CheckCircle className="w-5 h-5 text-green-500 mr-2" />
          <p className="text-sm text-green-700">{status.message}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="bg-yellow-50 border-l-4 border-yellow-500 p-3 mx-4 mt-2">
      <div className="flex items-center">
        <AlertCircle className="w-5 h-5 text-yellow-500 mr-2" />
        <div className="flex-1">
          <p className="text-sm text-yellow-700 font-medium">AI не настроен</p>
          <p className="text-xs text-yellow-600 mt-1">{status.message}</p>
        </div>
      </div>
    </div>
  )
}

