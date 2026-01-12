import { AlertTriangle, Users, FileWarning, Link2, DollarSign } from 'lucide-react';

export function WhatWeDetect() {
  const threats = [
    {
      icon: AlertTriangle,
      title: 'Мошенничество и обман',
      description: 'Распознаём схемы обмана, фальшивые предложения и попытки выманить деньги'
    },
    {
      icon: Users,
      title: 'Социальная инженерия',
      description: 'Выявляем манипуляции, давление и попытки получить личные данные'
    },
    {
      icon: FileWarning,
      title: 'Опасные файлы и APK',
      description: 'Проверяем файлы на наличие вредоносного кода и опасных программ'
    },
    {
      icon: Link2,
      title: 'Фишинговые ссылки',
      description: 'Обнаруживаем поддельные сайты и ссылки, ворующие данные'
    },
    {
      icon: DollarSign,
      title: 'Подозрительные предложения',
      description: 'Анализируем сомнительные схемы заработка и инвестиционные предложения'
    }
  ];

  return (
    <section className="py-24 bg-gradient-to-b from-slate-50 to-white">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-slate-900 mb-4">
            Что обнаруживает TeleSafe
          </h2>
          <p className="text-xl text-slate-600 max-w-2xl mx-auto">
            Комплексная защита от всех видов угроз
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {threats.map((threat, index) => (
            <div 
              key={index}
              className="bg-white rounded-2xl p-6 border border-slate-200 hover:border-cyan-200 hover:shadow-lg transition-all group"
            >
              <div className="w-12 h-12 bg-gradient-to-br from-cyan-50 to-blue-50 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                <threat.icon className="w-6 h-6 text-cyan-600" strokeWidth={2} />
              </div>
              
              <h3 className="text-lg text-slate-900 mb-2">
                {threat.title}
              </h3>
              
              <p className="text-slate-600 text-sm leading-relaxed">
                {threat.description}
              </p>
            </div>
          ))}
        </div>

        {/* Additional Info */}
        <div className="mt-12 bg-cyan-50 rounded-2xl p-8 text-center">
          <p className="text-slate-700">
            ИИ постоянно обучается и распознаёт новые виды угроз, чтобы ваша защита была всегда актуальной
          </p>
        </div>
      </div>
    </section>
  );
}
