import { Clock, Moon } from 'lucide-react';
import { Card } from './ui/card';
import { useState } from 'react';

interface LockScreenProps {
  onRequestTime: () => void;
}

export function LockScreen({ onRequestTime }: LockScreenProps) {
  const [requestSent, setRequestSent] = useState(false);

  const handleRequest = () => {
    setRequestSent(true);
    onRequestTime();
    setTimeout(() => setRequestSent(false), 3000);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center p-6">
      <div className="max-w-md w-full">
        {/* Animated Icon */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-24 h-24 bg-white bg-opacity-20 backdrop-blur-lg rounded-full animate-bounce">
            <Moon className="w-12 h-12 text-white" />
          </div>
        </div>

        {/* Main Card */}
        <Card className="bg-white shadow-2xl mb-6 animate-in fade-in slide-in-from-bottom-8 duration-700">
          <div className="p-8 text-center">
            <h1 className="text-3xl font-bold text-gray-900 mb-3">
              Время для отдыха! 😴
            </h1>
            <p className="text-gray-600 mb-6">
              Твое экранное время на сегодня закончилось. Самое время отдохнуть и заняться чем-то другим!
            </p>

            <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-6 mb-6">
              <Clock className="w-8 h-8 text-purple-600 mx-auto mb-3" />
              <p className="text-sm text-gray-700 mb-1">Устройство будет доступно завтра</p>
              <p className="text-2xl font-bold text-purple-600">07:00</p>
            </div>

            <div className="space-y-3">
              <button 
                onClick={handleRequest}
                disabled={requestSent}
                className={`w-full py-4 rounded-lg font-semibold transition-all ${
                  requestSent 
                    ? 'bg-green-500 text-white' 
                    : 'bg-gradient-to-r from-pink-500 to-purple-500 text-white hover:shadow-lg active:scale-95'
                }`}
              >
                {requestSent ? '✓ Запрос отправлен!' : '🙏 Попросить маму разблокировать'}
              </button>

              {requestSent && (
                <div className="bg-green-50 border border-green-200 rounded-lg p-3 animate-in fade-in slide-in-from-top-2">
                  <p className="text-sm text-green-800">
                    Мама получила твой запрос и скоро ответит!
                  </p>
                </div>
              )}
            </div>
          </div>
        </Card>

        {/* Suggestions Card */}
        <Card className="bg-white bg-opacity-90 backdrop-blur-lg">
          <div className="p-6">
            <h3 className="font-semibold text-gray-900 mb-4 text-center">
              А пока можно:
            </h3>
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-4 text-center">
                <div className="text-3xl mb-2">📚</div>
                <p className="text-sm font-medium text-gray-700">Почитать книгу</p>
              </div>
              <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-lg p-4 text-center">
                <div className="text-3xl mb-2">🎨</div>
                <p className="text-sm font-medium text-gray-700">Порисовать</p>
              </div>
              <div className="bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg p-4 text-center">
                <div className="text-3xl mb-2">⚽</div>
                <p className="text-sm font-medium text-gray-700">Поиграть</p>
              </div>
              <div className="bg-gradient-to-br from-pink-50 to-pink-100 rounded-lg p-4 text-center">
                <div className="text-3xl mb-2">👨‍👩‍👧</div>
                <p className="text-sm font-medium text-gray-700">С семьей</p>
              </div>
            </div>
          </div>
        </Card>

        {/* Time Display */}
        <div className="text-center mt-8 text-white">
          <p className="text-sm opacity-80 mb-1">Сейчас</p>
          <p className="text-4xl font-bold drop-shadow-lg">
            {new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}
          </p>
        </div>
      </div>
    </div>
  );
}