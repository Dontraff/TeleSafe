import { Heart, Home, Settings, Power } from 'lucide-react';

export function WhyTeleSafe() {
  const reasons = [
    {
      icon: Heart,
      title: 'Создан для обычных пользователей',
      description: 'Понятный интерфейс без технических терминов. Всё просто и наглядно — как должно быть'
    },
    {
      icon: Home,
      title: 'Подходит для всей семьи',
      description: 'Защитите себя, детей и пожилых родителей. Настройте уровень защиты для каждого члена семьи'
    },
    {
      icon: Settings,
      title: 'Простая установка и управление',
      description: 'Подключение за 2 минуты, минимум настроек. Всё работает сразу после активации'
    },
    {
      icon: Power,
      title: 'Можно отключить в любой момент',
      description: 'Никаких обязательств. Управляйте подпиской легко и без лишних вопросов'
    }
  ];

  return (
    <section className="py-24 bg-white">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-slate-900 mb-4">
            Почему TeleSafe
          </h2>
          <p className="text-xl text-slate-600 max-w-2xl mx-auto">
            Защита, которая действительно заботится о вас
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-8">
          {reasons.map((reason, index) => (
            <div 
              key={index}
              className="group"
            >
              <div className="bg-gradient-to-br from-slate-50 to-cyan-50/30 rounded-2xl p-8 h-full hover:shadow-xl transition-all">
                <div className="w-14 h-14 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform shadow-lg shadow-cyan-500/30">
                  <reason.icon className="w-7 h-7 text-white" strokeWidth={2} />
                </div>
                
                <h3 className="text-xl text-slate-900 mb-3">
                  {reason.title}
                </h3>
                
                <p className="text-slate-600 leading-relaxed">
                  {reason.description}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Social Proof */}
        <div className="mt-16 bg-gradient-to-r from-cyan-50 to-blue-50 rounded-3xl p-12">
          <div className="max-w-3xl mx-auto text-center">
            <div className="flex justify-center gap-1 mb-4">
              {[...Array(5)].map((_, i) => (
                <svg key={i} className="w-6 h-6 text-amber-400 fill-current" viewBox="0 0 20 20">
                  <path d="M10 15l-5.878 3.09 1.123-6.545L.489 6.91l6.572-.955L10 0l2.939 5.955 6.572.955-4.756 4.635 1.123 6.545z" />
                </svg>
              ))}
            </div>
            <p className="text-lg text-slate-700 italic mb-4">
              «Наконец-то спокойствие! Теперь не беспокоюсь за маму, когда она общается в Telegram. TeleSafe вовремя предупреждает о подозрительных сообщениях»
            </p>
            <p className="text-slate-600">
              — Елена, 42 года, пользователь тарифа «Защита семьи»
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
