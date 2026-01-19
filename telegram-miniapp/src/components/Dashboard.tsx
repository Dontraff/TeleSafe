import { useState, useEffect } from 'react'
import { BarChart3, Users, AlertTriangle, Shield, Smartphone } from 'lucide-react'
import { api } from '../lib/api'
import Stats from './Stats'
import Contacts from './Contacts'
import Threats from './Threats'
import Settings from './Settings'
import SessionSetup from './SessionSetup'
import AiStatusBanner from './AiStatusBanner'

type Tab = 'stats' | 'contacts' | 'threats' | 'settings' | 'session'

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('stats')
  const [stats, setStats] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      const data = await api.getStats()
      setStats(data)
    } catch (err) {
      console.error('Failed to load stats:', err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-blue-600 text-white p-4">
        <h1 className="text-xl font-bold">TeleSafe</h1>
        <p className="text-sm opacity-90">Система защиты от угроз</p>
      </div>
      <AiStatusBanner />
      <div className="flex border-b bg-white">
        <button
          onClick={() => setActiveTab('stats')}
          className={`flex-1 p-3 text-sm ${activeTab === 'stats' ? 'border-b-2 border-blue-500 text-blue-500' : 'text-gray-600'}`}
        >
          <BarChart3 className="w-5 h-5 mx-auto mb-1" />
          Статистика
        </button>
        <button
          onClick={() => setActiveTab('contacts')}
          className={`flex-1 p-3 text-sm ${activeTab === 'contacts' ? 'border-b-2 border-blue-500 text-blue-500' : 'text-gray-600'}`}
        >
          <Users className="w-5 h-5 mx-auto mb-1" />
          Контакты
        </button>
        <button
          onClick={() => setActiveTab('threats')}
          className={`flex-1 p-3 text-sm ${activeTab === 'threats' ? 'border-b-2 border-blue-500 text-blue-500' : 'text-gray-600'}`}
        >
          <AlertTriangle className="w-5 h-5 mx-auto mb-1" />
          Угрозы
        </button>
        <button
          onClick={() => setActiveTab('settings')}
          className={`flex-1 p-3 text-sm ${activeTab === 'settings' ? 'border-b-2 border-blue-500 text-blue-500' : 'text-gray-600'}`}
        >
          <Shield className="w-5 h-5 mx-auto mb-1" />
          Настройки
        </button>
        <button
          onClick={() => setActiveTab('session')}
          className={`flex-1 p-3 text-sm ${activeTab === 'session' ? 'border-b-2 border-blue-500 text-blue-500' : 'text-gray-600'}`}
        >
          <Smartphone className="w-5 h-5 mx-auto mb-1" />
          Сессия
        </button>
      </div>
      <div className="p-4">
        {activeTab === 'stats' && <Stats stats={stats} loading={loading} />}
        {activeTab === 'contacts' && <Contacts />}
        {activeTab === 'threats' && <Threats />}
        {activeTab === 'settings' && <Settings />}
        {activeTab === 'session' && <SessionSetup />}
      </div>
    </div>
  )
}

