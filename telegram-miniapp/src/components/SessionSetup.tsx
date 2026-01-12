import { useEffect, useState } from 'react'
import { api } from '../lib/api'

export default function SessionSetup() {
  const [config, setConfig] = useState<any>(null)
  const [status, setStatus] = useState<any>(null)
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [configData, statusData] = await Promise.all([
        api.getChildConfig(),
        api.getChildStatus(),
      ])
      setConfig(configData)
      setStatus(statusData)
    } catch (err) {
      console.error('Failed to load data:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleRequestCode = async () => {
    setActionLoading(true)
    try {
      await api.requestCode()
      alert('Код отправлен на телефон')
    } catch (err: any) {
      alert('Ошибка: ' + (err.response?.data?.detail || err.message))
    } finally {
      setActionLoading(false)
    }
  }

  const handleConfirmCode = async () => {
    if (!code) {
      alert('Введите код')
      return
    }
    setActionLoading(true)
    try {
      await api.confirmCode(code)
      alert('Авторизация успешна')
      loadData()
    } catch (err: any) {
      alert('Ошибка: ' + (err.response?.data?.detail || err.message))
    } finally {
      setActionLoading(false)
    }
  }

  const handleStart = async () => {
    setActionLoading(true)
    try {
      await api.startMonitoring()
      alert('Мониторинг запущен')
      loadData()
    } catch (err: any) {
      alert('Ошибка: ' + (err.response?.data?.detail || err.message))
    } finally {
      setActionLoading(false)
    }
  }

  const handleStop = async () => {
    setActionLoading(true)
    try {
      await api.stopMonitoring()
      alert('Мониторинг остановлен')
      loadData()
    } catch (err: any) {
      alert('Ошибка: ' + (err.response?.data?.detail || err.message))
    } finally {
      setActionLoading(false)
    }
  }

  if (loading) {
    return <div className="text-center py-8 text-gray-500">Загрузка...</div>
  }

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-lg shadow">
        <h3 className="font-semibold mb-2">Настройка сессии</h3>
        <p className="text-xs text-gray-500 mb-4">
          Оценка угроз выполняется только через AI
        </p>
        <div className="space-y-3">
          <div>
            <label className="block text-sm font-medium mb-1">Номер телефона</label>
            <input
              type="text"
              value={config?.phone || ''}
              onChange={(e) => setConfig({ ...config, phone: e.target.value })}
              placeholder="+79991234567"
              className="w-full px-3 py-2 border rounded"
            />
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleRequestCode}
              disabled={actionLoading || !config?.phone}
              className="flex-1 bg-blue-500 text-white py-2 rounded disabled:opacity-50"
            >
              Запросить код
            </button>
          </div>
          {config?.phone && (
            <div>
              <label className="block text-sm font-medium mb-1">Код подтверждения</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="12345"
                  className="flex-1 px-3 py-2 border rounded"
                />
                <button
                  onClick={handleConfirmCode}
                  disabled={actionLoading || !code}
                  className="bg-green-500 text-white px-4 py-2 rounded disabled:opacity-50"
                >
                  Подтвердить
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
      {status && (
        <div className="bg-white p-4 rounded-lg shadow">
          <h3 className="font-semibold mb-2">Статус мониторинга</h3>
          <p className="text-sm text-gray-600 mb-3">
            {status.running ? '✅ Запущен' : '⏸ Остановлен'}
          </p>
          <div className="flex gap-2">
            <button
              onClick={handleStart}
              disabled={actionLoading || status.running}
              className="flex-1 bg-green-500 text-white py-2 rounded disabled:opacity-50"
            >
              Запустить
            </button>
            <button
              onClick={handleStop}
              disabled={actionLoading || !status.running}
              className="flex-1 bg-red-500 text-white py-2 rounded disabled:opacity-50"
            >
              Остановить
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

