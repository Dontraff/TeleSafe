import { ChevronLeft, Clock, Lock, Smartphone, Moon } from 'lucide-react';
import { Card } from './ui/card';
import { Switch } from './ui/switch';
import { Slider } from './ui/slider';
import { useState } from 'react';

interface RulesSettingsProps {
  onBack: () => void;
}

const weekDays = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];

export function RulesSettings({ onBack }: RulesSettingsProps) {
  const [screenTimeLimit, setScreenTimeLimit] = useState([5]);
  const [sleepTimeEnabled, setSleepTimeEnabled] = useState(true);
  const [appBlockingEnabled, setAppBlockingEnabled] = useState(true);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-4 sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <button onClick={onBack} className="p-1">
            <ChevronLeft className="w-6 h-6" />
          </button>
          <h1 className="font-semibold">Правила и ограничения</h1>
        </div>
      </div>

      <div className="p-4 space-y-4">
        {/* Presets */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <h3 className="font-semibold">Быстрые пресеты</h3>
            <p className="text-sm text-gray-500 mt-1">Готовые наборы правил по возрасту</p>
          </div>
          <div className="p-4 space-y-3">
            <button className="w-full p-4 bg-blue-50 border-2 border-blue-500 rounded-lg text-left">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900">Младший школьник (7-10 лет)</p>
                  <p className="text-sm text-gray-500 mt-1">Строгий контроль, 3ч/день</p>
                </div>
                <div className="w-5 h-5 bg-blue-600 rounded-full flex items-center justify-center">
                  <svg className="w-3 h-3 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                </div>
              </div>
            </button>

            <button className="w-full p-4 bg-gray-50 border-2 border-gray-200 rounded-lg text-left">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900">Подросток (11-16 лет)</p>
                  <p className="text-sm text-gray-500 mt-1">Умеренный контроль, 5ч/день</p>
                </div>
              </div>
            </button>

            <button className="w-full p-4 bg-gray-50 border-2 border-gray-200 rounded-lg text-left">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900">Индивидуальная настройка</p>
                  <p className="text-sm text-gray-500 mt-1">Настроить вручную</p>
                </div>
              </div>
            </button>
          </div>
        </Card>

        {/* Screen Time */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Clock className="w-5 h-5 text-blue-600" />
                </div>
                <div>
                  <h3 className="font-semibold">Время экрана</h3>
                  <p className="text-sm text-gray-500">Дневной лимит использования</p>
                </div>
              </div>
              <Switch checked={true} />
            </div>
          </div>
          <div className="p-4">
            <div className="mb-6">
              <div className="flex items-center justify-between mb-4">
                <span className="text-sm text-gray-600">Максимум в день</span>
                <span className="text-2xl font-semibold text-blue-600">{screenTimeLimit[0]} ч</span>
              </div>
              <Slider
                value={screenTimeLimit}
                onValueChange={setScreenTimeLimit}
                min={1}
                max={10}
                step={0.5}
                className="w-full"
              />
              <div className="flex justify-between text-xs text-gray-400 mt-2">
                <span>1ч</span>
                <span>10ч</span>
              </div>
            </div>

            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-sm text-gray-600 mb-2">Предупреждать за:</p>
              <div className="flex gap-2">
                <button className="px-3 py-1 bg-white border border-gray-200 rounded-lg text-sm">15 мин</button>
                <button className="px-3 py-1 bg-blue-600 text-white rounded-lg text-sm">30 мин</button>
                <button className="px-3 py-1 bg-white border border-gray-200 rounded-lg text-sm">1 час</button>
              </div>
            </div>
          </div>
        </Card>

        {/* Sleep Time */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                  <Moon className="w-5 h-5 text-purple-600" />
                </div>
                <div>
                  <h3 className="font-semibold">Время сна</h3>
                  <p className="text-sm text-gray-500">Блокировка на ночь</p>
                </div>
              </div>
              <Switch checked={sleepTimeEnabled} onCheckedChange={setSleepTimeEnabled} />
            </div>
          </div>
          {sleepTimeEnabled && (
            <div className="p-4">
              <div className="grid grid-cols-2 gap-4 mb-4">
                <div>
                  <label className="text-sm text-gray-600 block mb-2">Начало</label>
                  <div className="p-3 bg-gray-50 rounded-lg border border-gray-200 text-center">
                    <span className="text-lg font-semibold text-gray-900">21:00</span>
                  </div>
                </div>
                <div>
                  <label className="text-sm text-gray-600 block mb-2">Окончание</label>
                  <div className="p-3 bg-gray-50 rounded-lg border border-gray-200 text-center">
                    <span className="text-lg font-semibold text-gray-900">07:00</span>
                  </div>
                </div>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                <p className="text-sm text-blue-800">💤 Устройство будет заблокировано в это время</p>
              </div>
            </div>
          )}
        </Card>

        {/* App Blocking */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                  <Lock className="w-5 h-5 text-red-600" />
                </div>
                <div>
                  <h3 className="font-semibold">Блокировка приложений</h3>
                  <p className="text-sm text-gray-500">Ограничить доступ</p>
                </div>
              </div>
              <Switch checked={appBlockingEnabled} onCheckedChange={setAppBlockingEnabled} />
            </div>
          </div>
          {appBlockingEnabled && (
            <div className="p-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                      <Smartphone className="w-5 h-5 text-red-600" />
                    </div>
                    <span className="text-sm text-gray-900">TikTok</span>
                  </div>
                  <Switch checked={true} />
                </div>

                <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
                      <Smartphone className="w-5 h-5 text-orange-600" />
                    </div>
                    <span className="text-sm text-gray-900">Instagram</span>
                  </div>
                  <Switch checked={true} />
                </div>

                <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                      <Smartphone className="w-5 h-5 text-blue-600" />
                    </div>
                    <span className="text-sm text-gray-900">Facebook</span>
                  </div>
                  <Switch checked={false} />
                </div>
              </div>

              <button className="w-full mt-4 p-3 border-2 border-dashed border-gray-300 rounded-lg text-gray-600 text-sm">
                + Добавить приложение
              </button>
            </div>
          )}
        </Card>

        {/* Schedule */}
        <Card className="shadow">
          <div className="p-4 border-b border-gray-100">
            <h3 className="font-semibold">Расписание по дням</h3>
            <p className="text-sm text-gray-500 mt-1">Настройте индивидуальное время для каждого дня</p>
          </div>
          <div className="p-4">
            <div className="space-y-3">
              {weekDays.map((day, index) => (
                <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <span className="font-medium text-gray-900 w-8">{day}</span>
                  <div className="flex-1 mx-4">
                    <div className="relative h-8">
                      <div className="absolute inset-0 bg-gray-200 rounded"></div>
                      <div 
                        className="absolute top-0 bottom-0 bg-blue-600 rounded"
                        style={{ 
                          left: index < 5 ? '33%' : '25%', 
                          right: index < 5 ? '12.5%' : '20%' 
                        }}
                      ></div>
                    </div>
                  </div>
                  <span className="text-sm text-gray-600 w-20 text-right">
                    {index < 5 ? '5 часов' : '6 часов'}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-4 bg-gray-50 rounded-lg p-3">
              <p className="text-sm text-gray-600">
                💡 Совет: В выходные дни можно добавить больше времени
              </p>
            </div>
          </div>
        </Card>

        {/* Save Button */}
        <div className="sticky bottom-0 bg-white border-t border-gray-200 p-4 -mx-4">
          <button 
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold"
            onClick={onBack}
          >
            Сохранить правила
          </button>
        </div>

        <div className="h-20"></div>
      </div>
    </div>
  );
}
