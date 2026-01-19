import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { CheckCircle, AlertCircle, Loader2 } from 'lucide-react'

export default function SessionSetup() {
  const [config, setConfig] = useState<any>(null)
  const [status, setStatus] = useState<any>(null)
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error' | null; text: string }>({ type: null, text: '' })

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
      setMessage({ type: 'error', text: 'Ошибка загрузки данных' })
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (type: 'success' | 'error', text: string) => {
    setMessage({ type, text })
    setTimeout(() => setMessage({ type: null, text: '' }), 5000)
  }

  const handleRequestCode = async () => {
    if (!config?.phone) {
      showMessage('error', 'Сначала укажите номер телефона и сохраните настройки')
      return
    }
    setActionLoading(true)
    setMessage({ type: null, text: '' })
    try {
      const result = await api.requestCode()
      showMessage('success', result.message || 'Код отправлен на телефон. Проверьте SMS.')
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Неизвестная ошибка'
      showMessage('error', `Ошибка: ${errorMsg}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleConfirmCode = async () => {
    if (!code) {
      showMessage('error', 'Введите код из SMS')
      return
    }
    setActionLoading(true)
    setMessage({ type: null, text: '' })
    try {
      await api.confirmCode(code)
      showMessage('success', 'Авторизация успешна! Сессия сохранена.')
      setCode('')
      loadData()
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Неизвестная ошибка'
      showMessage('error', `Ошибка: ${errorMsg}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleSaveConfig = async () => {
    if (!config?.phone) {
      showMessage('error', 'Укажите номер телефона')
      return
    }
    setActionLoading(true)
    setMessage({ type: null, text: '' })
    try {
      await api.updateChildConfig({
        platform: config.platform || 'android',
        phone: config.phone,
        history_limit: config.history_limit || 0,
      })
      showMessage('success', 'Настройки сохранены. Теперь можно запросить код.')
      loadData()
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Неизвестная ошибка'
      showMessage('error', `Ошибка: ${errorMsg}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleStart = async () => {
    setActionLoading(true)
    try {
      await api.startMonitoring()
      showMessage('success', 'Мониторинг запущен')
      loadData()
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Неизвестная ошибка'
      showMessage('error', `Ошибка: ${errorMsg}`)
    } finally {
      setActionLoading(false)
    }
  }

  const handleStop = async () => {
    setActionLoading(true)
    try {
      await api.stopMonitoring()
      showMessage('success', 'Мониторинг остановлен')
      loadData()
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Неизвестная ошибка'
      showMessage('error', `Ошибка: ${errorMsg}`)
    } finally {
      setActionLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-500">Загрузка...</span>
      </div>
    )
  }

  const hasConfig = config?.phone && config?.api_id

  return (
    <div className="space-y-4">
      {message.type && (
        <div className={`p-3 rounded-lg flex items-center gap-2 ${
          message.type === 'success' ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-800'
        }`}>
          {message.type === 'success' ? (
            <CheckCircle className="w-5 h-5" />
          ) : (
            <AlertCircle className="w-5 h-5" />
          )}
          <span className="text-sm">{message.text}</span>
        </div>
      )}

      <div className="bg-white p-4 rounded-lg shadow">
        <h3 className="font-semibold mb-2">Настройка сессии</h3>
        <p className="text-xs text-gray-500 mb-4">
          Оценка угроз выполняется только через AI. Используются базовые API ключи от Telegram.
        </p>
        <div className="space-y-3">
          <div>
            <label className="block text-sm font-medium mb-1">Платформа</label>
            <select
              value={config?.platform || 'android'}
              onChange={(e) => setConfig({ ...config, platform: e.target.value })}
              disabled={actionLoading}
              className="w-full px-3 py-2 border rounded disabled:opacity-50"
            >
              <option value="android">Android</option>
              <option value="ios">iOS</option>
              <option value="desktop">Desktop (Windows/Mac/Linux)</option>
              <option value="web">Web</option>
            </select>
            <p className="text-xs text-gray-400 mt-1">Выберите платформу аккаунта ребенка</p>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">
              Номер телефона <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={config?.phone || ''}
              onChange={(e) => setConfig({ ...config, phone: e.target.value })}
              placeholder="+79991234567"
              disabled={actionLoading}
              className="w-full px-3 py-2 border rounded disabled:opacity-50"
            />
            <p className="text-xs text-gray-400 mt-1">В формате +7XXXXXXXXXX</p>
          </div>
          
          {hasConfig && (
            <div className="bg-blue-50 p-2 rounded text-xs text-blue-800">
              ✅ Конфигурация сохранена. API ID: {config.api_id}, Платформа: {config.platform || 'android'}
            </div>
          )}

          <div className="flex gap-2">
            <button
              onClick={handleSaveConfig}
              disabled={actionLoading || !config?.phone}
              className="flex-1 bg-gray-500 text-white py-2 rounded disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              Сохранить настройки
            </button>
            <button
              onClick={handleRequestCode}
              disabled={actionLoading || !hasConfig}
              className="flex-1 bg-blue-500 text-white py-2 rounded disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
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
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  placeholder="12345"
                  disabled={actionLoading}
                  maxLength={6}
                  className="flex-1 px-3 py-2 border rounded disabled:opacity-50 text-center text-lg"
                />
                <button
                  onClick={handleConfirmCode}
                  disabled={actionLoading || !code || code.length < 4}
                  className="bg-green-500 text-white px-4 py-2 rounded disabled:opacity-50 flex items-center gap-2"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : '✓'}
                </button>
              </div>
              <p className="text-xs text-gray-400 mt-1">Код придет в SMS на указанный номер</p>
            </div>
          )}
        </div>
      </div>

      {status && (
        <div className="bg-white p-4 rounded-lg shadow">
          <h3 className="font-semibold mb-2">Статус мониторинга</h3>
          <div className="flex items-center gap-2 mb-3">
            {status.running ? (
              <>
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-sm text-gray-600">Запущен</span>
              </>
            ) : (
              <>
                <div className="w-2 h-2 bg-gray-400 rounded-full"></div>
                <span className="text-sm text-gray-600">Остановлен</span>
              </>
            )}
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleStart}
              disabled={actionLoading || status.running}
              className="flex-1 bg-green-500 text-white py-2 rounded disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              Запустить
            </button>
            <button
              onClick={handleStop}
              disabled={actionLoading || !status.running}
              className="flex-1 bg-red-500 text-white py-2 rounded disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              Остановить
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
