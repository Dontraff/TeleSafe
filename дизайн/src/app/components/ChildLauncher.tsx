import { Timer, Youtube, MessageSquare, Chrome, Camera, Music, BookOpen, Gamepad2, Heart } from 'lucide-react';
import { Card } from './ui/card';
import { useState, useEffect } from 'react';

interface ChildLauncherProps {
  onShowLockScreen: () => void;
}

const allowedApps = [
  { name: 'YouTube', icon: Youtube, color: 'bg-red-500', available: true },
  { name: 'Telegram', icon: MessageSquare, color: 'bg-blue-500', available: true },
  { name: 'Chrome', icon: Chrome, color: 'bg-yellow-500', available: true },
  { name: 'Камера', icon: Camera, color: 'bg-purple-500', available: true },
  { name: 'Музыка', icon: Music, color: 'bg-pink-500', available: true },
  { name: 'Книги', icon: BookOpen, color: 'bg-green-500', available: true },
  { name: 'Игры', icon: Gamepad2, color: 'bg-indigo-500', available: false },
  { name: 'Другое', icon: Heart, color: 'bg-orange-500', available: true },
];

export function ChildLauncher({ onShowLockScreen }: ChildLauncherProps) {
  const [timeRemaining, setTimeRemaining] = useState(165); // 2 hours 45 minutes in minutes
  const [requestSent, setRequestSent] = useState(false);

  useEffect(() => {
    const interval = setInterval(() => {
      setTimeRemaining((prev) => {
        if (prev <= 0) {
          onShowLockScreen();
          return 0;
        }
        return prev - 1;
      });
    }, 60000); // Update every minute

    return () => clearInterval(interval);
  }, [onShowLockScreen]);

  const hours = Math.floor(timeRemaining / 60);
  const minutes = timeRemaining % 60;

  const handleRequestTime = () => {
    setRequestSent(true);
    setTimeout(() => setRequestSent(false), 3000);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-400 via-pink-300 to-blue-300 p-6">
      {/* Header */}
      <div className="text-center mb-8 animate-in fade-in slide-in-from-top-4 duration-500">
        <div className="inline-flex items-center gap-2 bg-white bg-opacity-20 backdrop-blur-lg rounded-full px-6 py-3">
          <div className="w-8 h-8 bg-white rounded-full flex items-center justify-center">
            <span className="text-lg">👋</span>
          </div>
          <span className="text-white font-semibold">Привет, Алиса!</span>
        </div>
      </div>

      {/* Timer Card */}
      <Card className="mb-6 overflow-hidden bg-white shadow-2xl animate-in fade-in slide-in-from-bottom-8 duration-700">
        <div className="bg-gradient-to-r from-blue-500 to-purple-500 p-6 text-white text-center">
          <div className="flex items-center justify-center gap-2 mb-3">
            <Timer className="w-6 h-6" />
            <span className="text-lg">Осталось времени</span>
          </div>
          <div className="text-6xl font-bold mb-2">
            {hours}:{minutes.toString().padStart(2, '0')}
          </div>
          <div className="text-sm opacity-90">
            {hours > 0 ? `${hours} ${hours === 1 ? 'час' : 'часа'} ` : ''}
            {minutes} {minutes === 1 ? 'минута' : 'минут'}
          </div>
        </div>
        
        <div className="p-4">
          <div className="bg-blue-50 rounded-lg p-3 mb-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-gray-600">Использовано сегодня:</span>
              <span className="font-semibold text-gray-900">2ч 15м</span>
            </div>
            <div className="mt-2 bg-gray-200 rounded-full h-2 overflow-hidden">
              <div className="bg-gradient-to-r from-blue-500 to-purple-500 h-full" style={{ width: '45%' }}></div>
            </div>
          </div>

          <button 
            onClick={handleRequestTime}
            disabled={requestSent}
            className={`w-full py-3 rounded-lg font-semibold transition-all ${
              requestSent 
                ? 'bg-green-500 text-white' 
                : 'bg-gradient-to-r from-pink-500 to-purple-500 text-white hover:shadow-lg'
            }`}
          >
            {requestSent ? '✓ Запрос отправлен маме!' : '🙏 Попросить еще 15 минут'}
          </button>
        </div>
      </Card>

      {/* Apps Grid */}
      <div className="mb-6">
        <h3 className="text-white text-lg font-semibold mb-4 drop-shadow-lg">Твои приложения</h3>
        <div className="grid grid-cols-4 gap-4">
          {allowedApps.map((app, index) => (
            <button
              key={index}
              disabled={!app.available}
              className={`flex flex-col items-center gap-2 transition-transform active:scale-95 ${
                !app.available && 'opacity-50'
              }`}
            >
              <div className={`w-16 h-16 ${app.color} rounded-2xl flex items-center justify-center shadow-lg ${
                app.available ? 'hover:shadow-xl' : ''
              }`}>
                <app.icon className="w-8 h-8 text-white" />
              </div>
              <span className="text-white text-xs font-medium drop-shadow text-center">
                {app.name}
              </span>
              {!app.available && (
                <div className="text-xs bg-white bg-opacity-80 rounded-full px-2 py-0.5">
                  🔒
                </div>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Rules Card */}
      <Card className="bg-white bg-opacity-90 backdrop-blur-lg shadow-xl">
        <div className="p-4">
          <h3 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <span>📋</span>
            <span>Важные правила</span>
          </h3>
          <div className="space-y-2">
            <div className="flex items-start gap-2">
              <span className="text-green-500 mt-0.5">✓</span>
              <p className="text-sm text-gray-700">Не разговаривать с незнакомцами в интернете</p>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-green-500 mt-0.5">✓</span>
              <p className="text-sm text-gray-700">Выключить планшет в 21:00</p>
            </div>
            <div className="flex items-start gap-2">
              <span className="text-green-500 mt-0.5">✓</span>
              <p className="text-sm text-gray-700">Делать перерывы каждый час</p>
            </div>
          </div>
        </div>
      </Card>

      {/* Floating Elements */}
      <div className="fixed top-6 right-6 bg-white bg-opacity-20 backdrop-blur-lg rounded-full p-3">
        <div className="w-3 h-3 bg-green-400 rounded-full animate-pulse"></div>
      </div>

      <div className="fixed bottom-6 left-6 text-white text-sm bg-white bg-opacity-20 backdrop-blur-lg rounded-full px-4 py-2">
        <div className="flex items-center gap-2">
          <span>🔋</span>
          <span>85%</span>
        </div>
      </div>
    </div>
  );
}