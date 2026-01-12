import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Tooltip } from 'recharts'

interface StatsProps {
  stats: any
  loading: boolean
}

export default function Stats({ stats, loading }: StatsProps) {
  if (loading) {
    return <div className="text-center py-8 text-gray-500">Загрузка...</div>
  }

  if (!stats) {
    return <div className="text-center py-8 text-gray-500">Нет данных</div>
  }

  const chartData = stats.hours?.map((hour: number, idx: number) => ({
    hour: `${hour}:00`,
    count: stats.hourly_activity?.[idx] || 0,
  })) || []

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white p-4 rounded-lg shadow">
          <p className="text-sm text-gray-600">Сообщений сегодня</p>
          <p className="text-2xl font-bold">{stats.messages_today || 0}</p>
        </div>
        <div className="bg-white p-4 rounded-lg shadow">
          <p className="text-sm text-gray-600">Активных контактов</p>
          <p className="text-2xl font-bold">{stats.active_contacts || 0}</p>
        </div>
        <div className="bg-white p-4 rounded-lg shadow">
          <p className="text-sm text-gray-600">Угроз сегодня</p>
          <p className="text-2xl font-bold text-red-600">{stats.threats_today || 0}</p>
        </div>
        <div className="bg-white p-4 rounded-lg shadow">
          <p className="text-sm text-gray-600">Уровень риска</p>
          <p className="text-2xl font-bold capitalize">{stats.risk_level || 'unknown'}</p>
        </div>
      </div>
      {chartData.length > 0 && (
        <div className="bg-white p-4 rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Активность по часам</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chartData}>
              <XAxis dataKey="hour" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

