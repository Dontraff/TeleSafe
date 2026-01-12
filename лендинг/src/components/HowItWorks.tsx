import { Link2, Brain, Bell } from 'lucide-react';

export function HowItWorks() {
  const steps = [
    {
      icon: Link2,
      title: 'Подключаете Telegram',
      description: 'Простая и быстрая интеграция за пару минут. Никаких сложных настроек'
    },
    {
      icon: Brain,
      title: 'ИИ анализирует риски',
      description: 'Искусственный интеллект проверяет сообщения и вложения на признаки опасности'
    },
    {
      icon: Bell,
      title: 'Получаете уведомление',
      description: 'Понятное предупреждение об угрозе приходит сразу, когда это нужно'
    }
  ];

  return (
    <section id="how-it-works" className="py-24 bg-white">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-slate-900 mb-4">
            Как работает TeleSafe
          </h2>
          <p className="text-xl text-slate-600 max-w-2xl mx-auto">
            Три простых шага для вашего спокойствия
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {steps.map((step, index) => (
            <div key={index} className="relative">
              {/* Connector Line */}
              {index < steps.length - 1 && (
                <div className="hidden md:block absolute top-16 left-[60%] w-[80%] h-0.5 bg-gradient-to-r from-cyan-200 to-transparent"></div>
              )}
              
              <div className="relative bg-slate-50 rounded-2xl p-8 hover:shadow-xl transition-shadow">
                <div className="w-16 h-16 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-cyan-500/30">
                  <step.icon className="w-8 h-8 text-white" strokeWidth={2} />
                </div>
                
                <div className="absolute top-6 right-6 w-10 h-10 bg-white rounded-full flex items-center justify-center shadow-sm">
                  <span className="text-slate-400">{index + 1}</span>
                </div>
                
                <h3 className="text-xl text-slate-900 mb-3">
                  {step.title}
                </h3>
                
                <p className="text-slate-600 leading-relaxed">
                  {step.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
