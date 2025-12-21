import { ChevronLeft, Shield, MapPin, Battery, MessageSquare, Clock } from 'lucide-react';
import { Card } from './ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';

interface NotificationsScreenProps {
  onBack: () => void;
}

const notifications = {
  danger: [
    {
      id: 1,
      type: 'ai',
      title: 'AI: Необычная активность',
      description: 'Новый чат с неизвестным контактом @stranger123',
      time: 'Вчера, 18:42',
      read: false,
    },
    {
      id: 2,
      type: 'file',
      title: 'Заблокирован файл',
      description: 'Потенциально опасный .apk файл',
      time: '2 дня назад',
      read: true,
    },
  ],
  location: [
    {
      id: 3,
      type: 'arrived',
      title: 'Прибыла в школу',
      description: 'Школа №15, ул. Пушкина, 42',
      time: '1ч назад',
      read: true,
    },
    {
      id: 4,
      type: 'left',
      title: 'Покинула дом',
      description: 'ул. Ленина, 15',
      time: '3ч назад',
      read: true,
    },
    {
      id: 5,
      type: 'zone',
      title: 'Вышла из безопасной зоны',
      description: 'Геозона "Дом" - радиус 200м',
      time: '3ч назад',
      read: true,
    },
  ],
  requests: [
    {
      id: 6,
      type: 'time',
      title: 'Запрос на дополнительное время',
      description: 'Алиса просит еще 15 минут',
      time: '30 мин назад',
      read: false,
      pending: true,
    },
    {
      id: 7,
      type: 'app',
      title: 'Запрос на разблокировку приложения',
      description: 'Хочет открыть "TikTok"',
      time: '2ч назад',
      read: true,
      pending: false,
    },
  ],
  system: [
    {
      id: 8,
      type: 'battery',
      title: 'Низкий заряд батареи',
      description: 'Осталось 15%',
      time: '4ч назад',
      read: true,
    },
    {
      id: 9,
      type: 'online',
      title: 'Устройство включено',
      description: 'Доступ к приложениям разрешён',
      time: '5ч назад',
      read: true,
    },
  ],
};

export function NotificationsScreen({ onBack }: NotificationsScreenProps) {
  const getIcon = (type: string) => {
    switch (type) {
      case 'ai':
      case 'file':
        return <Shield className="w-5 h-5" />;
      case 'arrived':
      case 'left':
      case 'zone':
        return <MapPin className="w-5 h-5" />;
      case 'battery':
        return <Battery className="w-5 h-5" />;
      case 'time':
      case 'app':
        return <Clock className="w-5 h-5" />;
      default:
        return <MessageSquare className="w-5 h-5" />;
    }
  };

  const getIconColor = (type: string) => {
    switch (type) {
      case 'ai':
        return 'bg-yellow-100 text-yellow-600';
      case 'file':
        return 'bg-red-100 text-red-600';
      case 'arrived':
        return 'bg-green-100 text-green-600';
      case 'left':
      case 'zone':
        return 'bg-orange-100 text-orange-600';
      case 'battery':
        return 'bg-red-100 text-red-600';
      case 'time':
      case 'app':
        return 'bg-purple-100 text-purple-600';
      default:
        return 'bg-blue-100 text-blue-600';
    }
  };

  const renderNotification = (notification: any) => (
    <div
      key={notification.id}
      className={`p-4 flex items-start gap-3 ${!notification.read ? 'bg-blue-50' : ''}`}
    >
      <div className={`w-10 h-10 ${getIconColor(notification.type)} rounded-full flex items-center justify-center flex-shrink-0`}>
        {getIcon(notification.type)}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2 mb-1">
          <p className={`text-sm ${!notification.read ? 'font-semibold' : 'font-medium'} text-gray-900`}>
            {notification.title}
          </p>
          {!notification.read && (
            <div className="w-2 h-2 bg-blue-600 rounded-full flex-shrink-0 mt-1"></div>
          )}
        </div>
        <p className="text-sm text-gray-500 mb-2">{notification.description}</p>
        <div className="flex items-center justify-between">
          <p className="text-xs text-gray-400">{notification.time}</p>
          {notification.pending && (
            <div className="flex gap-2">
              <button className="px-3 py-1 bg-green-600 text-white text-xs rounded-lg">
                Разрешить
              </button>
              <button className="px-3 py-1 bg-gray-300 text-gray-700 text-xs rounded-lg">
                Отклонить
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  const unreadCount = [...notifications.danger, ...notifications.location, ...notifications.requests, ...notifications.system]
    .filter(n => !n.read).length;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <button onClick={onBack} className="p-1">
            <ChevronLeft className="w-6 h-6" />
          </button>
          <div className="flex-1">
            <h1 className="font-semibold">Уведомления</h1>
            {unreadCount > 0 && (
              <p className="text-sm text-blue-100">{unreadCount} непрочитанных</p>
            )}
          </div>
          <button className="text-sm px-3 py-1 bg-white bg-opacity-20 rounded-lg">
            Отметить все
          </button>
        </div>
      </div>

      <Tabs defaultValue="all" className="w-full">
        <TabsList className="w-full justify-start overflow-x-auto bg-white border-b border-gray-200 rounded-none sticky top-[72px] z-10">
          <TabsTrigger value="all">
            Все ({notifications.danger.length + notifications.location.length + notifications.requests.length + notifications.system.length})
          </TabsTrigger>
          <TabsTrigger value="danger" className="flex items-center gap-2">
            <Shield className="w-4 h-4" />
            Опасность ({notifications.danger.length})
          </TabsTrigger>
          <TabsTrigger value="location" className="flex items-center gap-2">
            <MapPin className="w-4 h-4" />
            Геозона ({notifications.location.length})
          </TabsTrigger>
          <TabsTrigger value="requests" className="flex items-center gap-2">
            <Clock className="w-4 h-4" />
            Запросы ({notifications.requests.length})
          </TabsTrigger>
        </TabsList>

        <div>
          <TabsContent value="all" className="mt-0">
            <Card className="shadow-sm">
              <div className="divide-y divide-gray-100">
                {[...notifications.danger, ...notifications.location, ...notifications.requests, ...notifications.system]
                  .sort((a, b) => a.id - b.id)
                  .reverse()
                  .map(renderNotification)}
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="danger" className="mt-0">
            <Card className="shadow-sm">
              <div className="divide-y divide-gray-100">
                {notifications.danger.map(renderNotification)}
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="location" className="mt-0">
            <Card className="shadow-sm">
              <div className="divide-y divide-gray-100">
                {notifications.location.map(renderNotification)}
              </div>
            </Card>
          </TabsContent>

          <TabsContent value="requests" className="mt-0">
            <Card className="shadow-sm">
              <div className="divide-y divide-gray-100">
                {notifications.requests.map(renderNotification)}
              </div>
            </Card>
            
            {notifications.requests.some(n => n.pending) && (
              <div className="p-4 bg-purple-50 border-t border-purple-100">
                <p className="text-sm text-purple-800 text-center">
                  ⏰ У вас есть ожидающие запросы от ребенка
                </p>
              </div>
            )}
          </TabsContent>
        </div>
      </Tabs>

      {/* Empty State for no notifications */}
      <div className="p-8 text-center hidden">
        <div className="w-20 h-20 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <Shield className="w-10 h-10 text-gray-400" />
        </div>
        <h3 className="font-semibold text-gray-900 mb-2">Нет уведомлений</h3>
        <p className="text-sm text-gray-500">Все уведомления появятся здесь</p>
      </div>
    </div>
  );
}
