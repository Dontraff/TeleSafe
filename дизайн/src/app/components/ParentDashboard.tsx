import { MapPin, Battery, Shield, Clock, Phone, Lock, Plus, Bell } from 'lucide-react';
import { Card } from './ui/card';
import { Button } from './ui/button';
import { ImageWithFallback } from './figma/ImageWithFallback';

interface ParentDashboardProps {
  onNavigate: (screen: string) => void;
}

export function ParentDashboard({ onNavigate }: ParentDashboardProps) {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 pb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Shield className="w-6 h-6" />
            <span className="font-semibold">Telesafe</span>
          </div>
          <button onClick={() => onNavigate('notifications')} className="relative">
            <Bell className="w-6 h-6" />
            <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">3</span>
          </button>
        </div>
        
        {/* Child Selector */}
        <div className="flex gap-2 overflow-x-auto">
          <button className="bg-white bg-opacity-20 backdrop-blur px-4 py-2 rounded-lg flex items-center gap-2 whitespace-nowrap">
            <div className="w-8 h-8 bg-blue-300 rounded-full flex items-center justify-center">А</div>
            <span>Алиса</span>
          </button>
          <button className="bg-white bg-opacity-10 backdrop-blur px-4 py-2 rounded-lg flex items-center gap-2 whitespace-nowrap opacity-70">
            <div className="w-8 h-8 bg-blue-200 rounded-full flex items-center justify-center">М</div>
            <span>Максим</span>
          </button>
        </div>
      </div>

      <div className="p-4 space-y-4 -mt-4">
        {/* Map Card */}
        <Card className="overflow-hidden shadow-lg animate-in fade-in slide-in-from-bottom-4 duration-500">
          <div className="relative h-48">
            <ImageWithFallback 
              src="https://images.unsplash.com/photo-1619468129361-605ebea04b44?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxtYXAlMjBsb2NhdGlvbnxlbnwxfHx8fDE3NjYyNTk5NzN8MA&ixlib=rb-4.1.0&q=80&w=1080"
              alt="Location map"
              className="w-full h-full object-cover"
            />
            <div className="absolute bottom-3 left-3 bg-white rounded-full p-2 shadow-lg animate-pulse">
              <MapPin className="w-5 h-5 text-blue-600" />
            </div>
            <div className="absolute top-3 right-3 bg-white rounded-lg px-3 py-1 shadow-lg">
              <div className="flex items-center gap-1 text-sm">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span>Сейчас: Школа №15</span>
              </div>
            </div>
          </div>
          <div className="p-4">
            <button 
              onClick={() => onNavigate('child-profile')}
              className="text-blue-600 text-sm flex items-center gap-1"
            >
              Подробнее о местоположении
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>
        </Card>

        {/* Status Cards */}
        <div className="grid grid-cols-3 gap-3">
          <Card className="p-4 text-center shadow hover:shadow-lg transition-shadow cursor-pointer">
            <Battery className="w-6 h-6 mx-auto mb-2 text-green-600" />
            <div className="text-2xl font-semibold text-gray-900">85%</div>
            <div className="text-xs text-gray-500 mt-1">Батарея</div>
          </Card>
          
          <Card className="p-4 text-center shadow hover:shadow-lg transition-shadow cursor-pointer">
            <Clock className="w-6 h-6 mx-auto mb-2 text-blue-600" />
            <div className="text-2xl font-semibold text-gray-900">2ч 15м</div>
            <div className="text-xs text-gray-500 mt-1">В сети</div>
          </Card>
          
          <Card className="p-4 text-center shadow hover:shadow-lg transition-shadow cursor-pointer">
            <Shield className="w-6 h-6 mx-auto mb-2 text-green-600" />
            <div className="text-2xl font-semibold text-gray-900">0</div>
            <div className="text-xs text-gray-500 mt-1">Угроз</div>
          </Card>
        </div>

        {/* Recent Activity */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <h3 className="font-semibold text-gray-900">Последние события</h3>
          </div>
          <div className="divide-y divide-gray-100">
            <div className="p-4 flex items-start gap-3">
              <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0">
                <MapPin className="w-5 h-5 text-green-600" />
              </div>
              <div className="flex-1">
                <p className="text-sm text-gray-900">Прибыла в школу</p>
                <p className="text-xs text-gray-500 mt-1">08:15, Школа №15</p>
              </div>
              <span className="text-xs text-gray-400">1ч назад</span>
            </div>
            
            <div className="p-4 flex items-start gap-3">
              <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0">
                <Clock className="w-5 h-5 text-blue-600" />
              </div>
              <div className="flex-1">
                <p className="text-sm text-gray-900">Включено устройство</p>
                <p className="text-xs text-gray-500 mt-1">Доступ к приложениям разрешён</p>
              </div>
              <span className="text-xs text-gray-400">2ч назад</span>
            </div>
            
            <div className="p-4 flex items-start gap-3">
              <div className="w-10 h-10 bg-yellow-100 rounded-full flex items-center justify-center flex-shrink-0">
                <Shield className="w-5 h-5 text-yellow-600" />
              </div>
              <div className="flex-1">
                <p className="text-sm text-gray-900">AI: Необычная активность</p>
                <p className="text-xs text-gray-500 mt-1">Новый чат с неизвестным контактом</p>
              </div>
              <span className="text-xs text-gray-400">Вчера</span>
            </div>
          </div>
          <div className="p-3 border-t border-gray-100">
            <button className="text-blue-600 text-sm w-full text-center">Смотреть всё</button>
          </div>
        </Card>

        {/* Quick Actions */}
        <div>
          <h3 className="font-semibold text-gray-900 mb-3 px-1">Быстрые действия</h3>
          <div className="grid grid-cols-2 gap-3">
            <Button 
              variant="outline" 
              className="h-auto py-4 flex flex-col gap-2"
              onClick={() => onNavigate('rules')}
            >
              <Plus className="w-6 h-6" />
              <span className="text-sm">Добавить время</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-auto py-4 flex flex-col gap-2"
            >
              <Phone className="w-6 h-6" />
              <span className="text-sm">Позвонить</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-auto py-4 flex flex-col gap-2"
            >
              <Lock className="w-6 h-6 text-red-600" />
              <span className="text-sm text-red-600">Заблокировать</span>
            </Button>
            
            <Button 
              variant="outline" 
              className="h-auto py-4 flex flex-col gap-2"
              onClick={() => onNavigate('rules')}
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
              </svg>
              <span className="text-sm">Настроить правила</span>
            </Button>
          </div>
        </div>

        {/* Bottom Padding */}
        <div className="h-20"></div>
      </div>

      {/* Bottom Navigation */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 px-4 py-3 flex justify-around items-center max-w-md mx-auto">
        <button className="flex flex-col items-center gap-1 text-blue-600">
          <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24">
            <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" />
          </svg>
          <span className="text-xs">Главная</span>
        </button>
        
        <button 
          className="flex flex-col items-center gap-1 text-gray-400"
          onClick={() => onNavigate('child-profile')}
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
          <span className="text-xs">Профиль</span>
        </button>
        
        <button 
          className="flex flex-col items-center gap-1 text-gray-400"
          onClick={() => onNavigate('rules')}
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
          </svg>
          <span className="text-xs">Правила</span>
        </button>
        
        <button 
          className="flex flex-col items-center gap-1 text-gray-400"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          <span className="text-xs">Настройки</span>
        </button>
      </div>
    </div>
  );
}