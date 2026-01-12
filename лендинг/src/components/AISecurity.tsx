import { Shield, Eye, Lock, UserCheck } from 'lucide-react';

export function AISecurity() {
  const principles = [
    {
      icon: Eye,
      title: 'ИИ анализирует только признаки риска',
      description: 'Система не сохраняет содержание ваших сообщений, а проверяет только паттерны и признаки угроз'
    },
    {
      icon: Lock,
      title: 'Мы не храним переписки',
      description: 'Все сообщения проверяются мгновенно и не сохраняются на наших серверах'
    },
    {
      icon: Shield,
      title: 'Мы не читаем сообщения вручную',
      description: 'Анализ выполняется только автоматически — никто из сотрудников не имеет доступа к вашим данным'
    },
    {
      icon: UserCheck,
      title: 'Все данные под вашим контролем',
      description: 'Вы можете в любой момент отключить защиту или настроить её по своему усмотрению'
    }
  ];

  return (
    <section className="py-24 bg-gradient-to-b from-white to-slate-50">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-green-50 rounded-full mb-4">
            <Shield className="w-4 h-4 text-green-600" />
            <span className="text-sm text-green-700">Безопасность и приватность</span>
          </div>
          
          <h2 className="text-4xl text-slate-900 mb-4">
            Искусственный интеллект и безопасность
          </h2>
          <p className="text-xl text-slate-600 max-w-3xl mx-auto">
            Ваша приватность — наш главный приоритет. TeleSafe работает с полной прозрачностью
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-6 mb-12">
          {principles.map((principle, index) => (
            <div 
              key={index}
              className="bg-white rounded-2xl p-8 border border-slate-200 hover:shadow-lg transition-shadow"
            >
              <div className="w-12 h-12 bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl flex items-center justify-center mb-4">
                <principle.icon className="w-6 h-6 text-green-600" strokeWidth={2} />
              </div>
              
              <h3 className="text-xl text-slate-900 mb-3">
                {principle.title}
              </h3>
              
              <p className="text-slate-600 leading-relaxed">
                {principle.description}
              </p>
            </div>
          ))}
        </div>

        {/* Trust Statement */}
        <div className="bg-gradient-to-r from-slate-900 to-slate-800 rounded-3xl p-12 text-center">
          <div className="max-w-3xl mx-auto">
            <Shield className="w-16 h-16 text-cyan-400 mx-auto mb-6" strokeWidth={1.5} />
            <h3 className="text-3xl text-white mb-4">
              Защита без вмешательства
            </h3>
            <p className="text-slate-300 text-lg leading-relaxed">
              TeleSafe не блокирует сообщения и не вмешивается в вашу переписку. Мы только предупреждаем о возможных рисках, а решение всегда остаётся за вами
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
