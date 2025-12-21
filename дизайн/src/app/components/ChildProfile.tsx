import { MapPin, Activity, MessageSquare, Settings, ChevronLeft, TrendingUp, Globe, Youtube, Chrome } from 'lucide-react';
import { Card } from './ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

interface ChildProfileProps {
  onBack: () => void;
}

const activityData = [
  { day: 'Пн', hours: 3.5 },
  { day: 'Вт', hours: 4.2 },
  { day: 'Ср', hours: 2.8 },
  { day: 'Чт', hours: 5.1 },
  { day: 'Пт', hours: 4.5 },
  { day: 'Сб', hours: 6.2 },
  { day: 'Вс', hours: 5.8 },
];

const appUsageData = [
  { name: 'YouTube', value: 35, color: '#FF0000' },
  { name: 'Telegram', value: 25, color: '#0088CC' },
  { name: 'Игры', value: 20, color: '#4CAF50' },
  { name: 'Chrome', value: 15, color: '#FFC107' },
  { name: 'Другое', value: 5, color: '#9E9E9E' },
];

const topApps = [
  { name: 'YouTube', time: '2ч 15м', icon: Youtube, color: 'bg-red-100 text-red-600' },
  { name: 'Telegram', time: '1ч 45м', icon: MessageSquare, color: 'bg-blue-100 text-blue-600' },
  { name: 'Игры', time: '1ч 30м', icon: Activity, color: 'bg-green-100 text-green-600' },
  { name: 'Chrome', time: '58м', icon: Chrome, color: 'bg-yellow-100 text-yellow-600' },
];

export function ChildProfile({ onBack }: ChildProfileProps) {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 sticky top-0 z-10">
        <div className="flex items-center gap-3 mb-4">
          <button onClick={onBack} className="p-1">
            <ChevronLeft className="w-6 h-6" />
          </button>
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-blue-300 rounded-full flex items-center justify-center text-xl">А</div>
            <div>
              <h1 className="font-semibold">Алиса</h1>
              <p className="text-sm text-blue-100">10 лет</p>
            </div>
          </div>
        </div>
      </div>

      <Tabs defaultValue="location" className="w-full">
        <TabsList className="w-full justify-start overflow-x-auto bg-white border-b border-gray-200 rounded-none sticky top-[88px] z-10">
          <TabsTrigger value="location" className="flex items-center gap-2">
            <MapPin className="w-4 h-4" />
            Местоположение
          </TabsTrigger>
          <TabsTrigger value="activity" className="flex items-center gap-2">
            <Activity className="w-4 h-4" />
            Активность
          </TabsTrigger>
          <TabsTrigger value="telegram" className="flex items-center gap-2">
            <MessageSquare className="w-4 h-4" />
            Telegram
          </TabsTrigger>
          <TabsTrigger value="rules" className="flex items-center gap-2">
            <Settings className="w-4 h-4" />
            Ограничения
          </TabsTrigger>
        </TabsList>

        <div className="p-4">
          <TabsContent value="location" className="mt-0 space-y-4">
            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Текущее местоположение</h3>
              </div>
              <div className="p-4">
                <div className="flex items-start gap-3 mb-4">
                  <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0">
                    <MapPin className="w-5 h-5 text-green-600" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-gray-900">Школа №15</p>
                    <p className="text-sm text-gray-500 mt-1">ул. Пушкина, 42</p>
                    <p className="text-xs text-gray-400 mt-1">Обновлено: 2 минуты назад</p>
                  </div>
                </div>
                <div className="bg-green-50 border border-green-200 rounded-lg p-3">
                  <p className="text-sm text-green-800">✓ В безопасной зоне</p>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Геозоны</h3>
              </div>
              <div className="divide-y divide-gray-100">
                <div className="p-4 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
                      </svg>
                    </div>
                    <div>
                      <p className="font-medium text-gray-900">Дом</p>
                      <p className="text-sm text-gray-500">Радиус 200м</p>
                    </div>
                  </div>
                  <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                </div>
                
                <div className="p-4 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-purple-100 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                      </svg>
                    </div>
                    <div>
                      <p className="font-medium text-gray-900">Школа</p>
                      <p className="text-sm text-gray-500">Радиус 150м</p>
                    </div>
                  </div>
                  <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">История перемещений</h3>
              </div>
              <div className="divide-y divide-gray-100">
                <div className="p-4">
                  <div className="flex items-start gap-3">
                    <div className="text-xs text-gray-500 w-12">08:15</div>
                    <div className="flex-1">
                      <p className="text-sm text-gray-900">Школа №15</p>
                      <p className="text-xs text-gray-500">ул. Пушкина, 42</p>
                    </div>
                  </div>
                </div>
                <div className="p-4">
                  <div className="flex items-start gap-3">
                    <div className="text-xs text-gray-500 w-12">07:45</div>
                    <div className="flex-1">
                      <p className="text-sm text-gray-900">Дом</p>
                      <p className="text-xs text-gray-500">ул. Ленина, 15</p>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="activity" className="mt-0 space-y-4">
            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Активность за неделю</h3>
              </div>
              <div className="p-4">
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={activityData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="hours" fill="#3b82f6" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
                <div className="mt-4 grid grid-cols-3 gap-4 text-center">
                  <div>
                    <p className="text-2xl font-semibold text-gray-900">4.5</p>
                    <p className="text-xs text-gray-500">Часов/день</p>
                  </div>
                  <div>
                    <p className="text-2xl font-semibold text-gray-900">31.1</p>
                    <p className="text-xs text-gray-500">Часов/неделя</p>
                  </div>
                  <div className="flex items-center justify-center gap-1">
                    <TrendingUp className="w-4 h-4 text-orange-500" />
                    <div>
                      <p className="text-2xl font-semibold text-orange-500">+15%</p>
                      <p className="text-xs text-gray-500">За неделю</p>
                    </div>
                  </div>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Топ приложений</h3>
              </div>
              <div className="divide-y divide-gray-100">
                {topApps.map((app, index) => (
                  <div key={index} className="p-4 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className={`w-10 h-10 ${app.color} rounded-lg flex items-center justify-center`}>
                        <app.icon className="w-5 h-5" />
                      </div>
                      <p className="font-medium text-gray-900">{app.name}</p>
                    </div>
                    <p className="text-sm text-gray-500">{app.time}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Распределение времени</h3>
              </div>
              <div className="p-4 flex flex-col items-center">
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie
                      data={appUsageData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={80}
                      paddingAngle={2}
                      dataKey="value"
                    >
                      {appUsageData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="grid grid-cols-2 gap-3 w-full mt-4">
                  {appUsageData.map((item, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }}></div>
                      <span className="text-sm text-gray-600">{item.name}: {item.value}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="telegram" className="mt-0 space-y-4">
            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">AI Анализ безопасности</h3>
              </div>
              <div className="p-4">
                <div className="bg-green-50 border border-green-200 rounded-lg p-4 mb-4">
                  <div className="flex items-center gap-2 mb-2">
                    <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                      </svg>
                    </div>
                    <h4 className="font-semibold text-green-900">Всё в порядке</h4>
                  </div>
                  <p className="text-sm text-green-700">Подозрительной активности не обнаружено</p>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="bg-gray-50 rounded-lg p-3">
                    <p className="text-2xl font-semibold text-gray-900">24</p>
                    <p className="text-xs text-gray-500 mt-1">Диалогов</p>
                  </div>
                  <div className="bg-gray-50 rounded-lg p-3">
                    <p className="text-2xl font-semibold text-gray-900">0</p>
                    <p className="text-xs text-gray-500 mt-1">Угроз</p>
                  </div>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Недавние предупреждения</h3>
              </div>
              <div className="divide-y divide-gray-100">
                <div className="p-4 flex items-start gap-3">
                  <div className="w-10 h-10 bg-yellow-100 rounded-full flex items-center justify-center flex-shrink-0">
                    <svg className="w-5 h-5 text-yellow-600" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                    </svg>
                  </div>
                  <div className="flex-1">
                    <p className="text-sm text-gray-900">Новый неизвестный контакт</p>
                    <p className="text-xs text-gray-500 mt-1">Пользователь @stranger123 начал диалог</p>
                    <p className="text-xs text-gray-400 mt-2">Вчера, 18:42</p>
                  </div>
                  <button className="text-blue-600 text-sm">Просмотр</button>
                </div>
                
                <div className="p-4 flex items-start gap-3">
                  <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0">
                    <svg className="w-5 h-5 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                    </svg>
                  </div>
                  <div className="flex-1">
                    <p className="text-sm text-gray-900">Заблокирован файл</p>
                    <p className="text-xs text-gray-500 mt-1">Потенциально опасный .apk файл</p>
                    <p className="text-xs text-gray-400 mt-2">2 дня назад</p>
                  </div>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Статистика</h3>
              </div>
              <div className="p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Сообщений за неделю</span>
                  <span className="font-semibold text-gray-900">342</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Проверено AI</span>
                  <span className="font-semibold text-gray-900">100%</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Файлов заблокировано</span>
                  <span className="font-semibold text-gray-900">1</span>
                </div>
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="rules" className="mt-0 space-y-4">
            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Активные ограничения</h3>
              </div>
              <div className="divide-y divide-gray-100">
                <div className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-gray-900">Время экрана</span>
                    <span className="text-sm text-green-600">Активно</span>
                  </div>
                  <p className="text-sm text-gray-500">Максимум 5 часов в день</p>
                  <div className="mt-3 bg-gray-200 rounded-full h-2 overflow-hidden">
                    <div className="bg-blue-600 h-full" style={{ width: '45%' }}></div>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">2ч 15м использовано сегодня</p>
                </div>
                
                <div className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-gray-900">Время сна</span>
                    <span className="text-sm text-green-600">Активно</span>
                  </div>
                  <p className="text-sm text-gray-500">21:00 - 07:00</p>
                </div>
                
                <div className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-gray-900">Блокировка приложений</span>
                    <span className="text-sm text-green-600">Активно</span>
                  </div>
                  <p className="text-sm text-gray-500">3 приложения заблокированы</p>
                </div>
              </div>
            </Card>

            <Card className="shadow">
              <div className="p-4 border-b border-gray-100">
                <h3 className="font-semibold">Разрешённые приложения</h3>
              </div>
              <div className="p-4 grid grid-cols-4 gap-3">
                <div className="flex flex-col items-center gap-2">
                  <div className="w-12 h-12 bg-red-100 rounded-lg flex items-center justify-center">
                    <Youtube className="w-6 h-6 text-red-600" />
                  </div>
                  <span className="text-xs text-gray-600 text-center">YouTube</span>
                </div>
                <div className="flex flex-col items-center gap-2">
                  <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                    <MessageSquare className="w-6 h-6 text-blue-600" />
                  </div>
                  <span className="text-xs text-gray-600 text-center">Telegram</span>
                </div>
                <div className="flex flex-col items-center gap-2">
                  <div className="w-12 h-12 bg-yellow-100 rounded-lg flex items-center justify-center">
                    <Chrome className="w-6 h-6 text-yellow-600" />
                  </div>
                  <span className="text-xs text-gray-600 text-center">Chrome</span>
                </div>
                <div className="flex flex-col items-center gap-2">
                  <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                    <Activity className="w-6 h-6 text-green-600" />
                  </div>
                  <span className="text-xs text-gray-600 text-center">Игры</span>
                </div>
              </div>
            </Card>
          </TabsContent>
        </div>
      </Tabs>
    </div>
  );
}
