import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Save } from 'lucide-react'

export default function Settings() {
  const [settings, setSettings] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    loadSettings()
  }, [])

  const loadSettings = async () => {
    try {
      const data = await api.getSettings()
      setSettings(data)
    } catch (err) {
      console.error('Failed to load settings:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await api.updateSettings(settings)
      alert('Настройки сохранены')
    } catch (err) {
      console.error('Failed to save settings:', err)
      alert('Ошибка сохранения')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return <div className="text-center py-8 text-gray-500">Загрузка...</div>
  }

  if (!settings) {
    return <div className="text-center py-8 text-gray-500">Нет настроек</div>
  }

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-lg shadow">
        <label className="block mb-2">
          <span className="text-sm font-medium">Мониторинг включен</span>
          <input
            type="checkbox"
            checked={settings.monitoring_enabled || false}
            onChange={(e) => setSettings({ ...settings, monitoring_enabled: e.target.checked })}
            className="ml-2"
          />
        </label>
        <p className="text-xs text-gray-500 mt-1">
          Включение/выключение AI-анализа сообщений
        </p>
      </div>
      <div className="bg-white p-4 rounded-lg shadow">
        <label className="block mb-2">
          <span className="text-sm font-medium">Чувствительность</span>
          <input
            type="range"
            min="0"
            max="100"
            value={settings.sensitivity || 60}
            onChange={(e) => setSettings({ ...settings, sensitivity: parseInt(e.target.value) })}
            className="w-full mt-2"
          />
          <div className="flex justify-between text-xs text-gray-500 mt-1">
            <span>0</span>
            <span className="font-semibold">{settings.sensitivity || 60}</span>
            <span>100</span>
          </div>
        </label>
        <p className="text-xs text-gray-500 mt-1">
          Порог для уведомлений об угрозах (AI-оценка)
        </p>
      </div>
      <button
        onClick={handleSave}
        disabled={saving}
        className="w-full bg-blue-500 text-white py-3 rounded-lg font-medium flex items-center justify-center gap-2 disabled:opacity-50"
      >
        <Save className="w-5 h-5" />
        {saving ? 'Сохранение...' : 'Сохранить'}
      </button>
    </div>
  )
}

