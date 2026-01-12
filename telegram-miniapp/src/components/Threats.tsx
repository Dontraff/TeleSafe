import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { AlertTriangle } from 'lucide-react'

export default function Threats() {
  const [threats, setThreats] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadThreats()
  }, [])

  const loadThreats = async () => {
    try {
      const data = await api.getThreats()
      setThreats(data)
    } catch (err) {
      console.error('Failed to load threats:', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div className="text-center py-8 text-gray-500">Загрузка...</div>
  }

  if (threats.length === 0) {
    return (
      <div className="text-center py-8">
        <AlertTriangle className="w-12 h-12 text-green-500 mx-auto mb-2" />
        <p className="text-gray-600">AI не обнаружил угроз</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <h2 className="text-lg font-semibold mb-4">AI-угрозы</h2>
      {threats.map((threat) => (
        <div key={threat.id} className="bg-red-50 border border-red-200 p-4 rounded-lg">
          <div className="flex items-start gap-2">
            <AlertTriangle className="w-5 h-5 text-red-500 mt-0.5" />
            <div className="flex-1">
              <h3 className="font-semibold text-red-700">{threat.contact_name || 'Неизвестный'}</h3>
              <p className="text-sm text-red-600 mt-1">{threat.reason || 'Угроза обнаружена'}</p>
              <p className="text-xs text-gray-500 mt-2">
                {threat.created_at ? new Date(threat.created_at).toLocaleString('ru-RU') : ''}
              </p>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

