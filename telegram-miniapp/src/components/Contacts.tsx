import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { Shield, ShieldAlert, ShieldCheck } from 'lucide-react'

export default function Contacts() {
  const [contacts, setContacts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadContacts()
  }, [])

  const loadContacts = async () => {
    try {
      const data = await api.getContacts()
      setContacts(data)
    } catch (err) {
      console.error('Failed to load contacts:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleBlock = async (id: number) => {
    if (!confirm('Заблокировать контакт?')) return
    try {
      await api.blockContact(id)
      loadContacts()
    } catch (err) {
      console.error('Failed to block contact:', err)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'danger':
        return <ShieldAlert className="w-5 h-5 text-red-500" />
      case 'warning':
        return <ShieldAlert className="w-5 h-5 text-yellow-500" />
      case 'safe':
        return <ShieldCheck className="w-5 h-5 text-green-500" />
      default:
        return <Shield className="w-5 h-5 text-gray-500" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'danger':
        return 'bg-red-50 border-red-200'
      case 'warning':
        return 'bg-yellow-50 border-yellow-200'
      case 'safe':
        return 'bg-green-50 border-green-200'
      default:
        return 'bg-gray-50 border-gray-200'
    }
  }

  if (loading) {
    return <div className="text-center py-8 text-gray-500">Загрузка...</div>
  }

  if (contacts.length === 0) {
    return <div className="text-center py-8 text-gray-500">Нет контактов</div>
  }

  return (
    <div className="space-y-3">
      {contacts.map((contact) => (
        <div
          key={contact.id}
          className={`p-4 rounded-lg border ${getStatusColor(contact.status)}`}
        >
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-2">
                {getStatusIcon(contact.status)}
                <h3 className="font-semibold">{contact.name || 'Неизвестный'}</h3>
              </div>
              <p className="text-sm text-gray-600 mb-1">
                Оценка ИИ: {contact.threat_score || 0}/100
              </p>
              {contact.reason && (
                <p className="text-xs text-gray-500">Причины (ИИ): {contact.reason}</p>
              )}
              {contact.status === 'unknown' && (
                <p className="text-xs text-yellow-600 mt-1">AI не настроен</p>
              )}
            </div>
            {contact.status !== 'blocked' && (
              <button
                onClick={() => handleBlock(contact.id)}
                className="px-3 py-1 text-sm bg-red-500 text-white rounded"
              >
                Заблокировать
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

