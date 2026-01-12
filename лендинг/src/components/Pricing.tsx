import { Check, User, Users } from 'lucide-react';
import { Button } from './ui/button';

import { useNavigate } from 'react-router-dom';
import { useState } from 'react';

export function Pricing() {
  const navigate = useNavigate();
  const [selectedPeriod, setSelectedPeriod] = useState<'month' | '6months' | 'year'>('6months');

  const plans = [
    {
      icon: User,
      name: 'Базовая защита',
      slug: 'basic',
      description: 'Для индивидуального использования',
      prices: {
        month: 180,
        '6months': 900,
        year: 1510
      },
      periodPrices: {
        month: { price: 180, label: '180₽/мес' },
        '6months': { price: 900, pricePerMonth: 150, label: '900₽ за 6 мес', savings: 180 },
        year: { price: 1510, pricePerMonth: 126, label: '1,510₽ за год', savings: 650 }
      },
      features: [
        'Уведомления об угрозах',
        'Проверка файлов и ссылок',
        'Анализ сообщений с помощью ИИ',
        'Минимальные настройки',
        'Круглосуточная работа',
        '1 устройство'
      ],
      highlighted: false
    },
    {
      icon: Users,
      name: 'Защита семьи',
      slug: 'family',
      description: 'Для детей и близких',
      prices: {
        month: 240,
        '6months': 1200,
        year: 2020
      },
      periodPrices: {
        month: { price: 240, label: '240₽/мес' },
        '6months': { price: 1200, pricePerMonth: 200, label: '1,200₽ за 6 мес', savings: 240 },
        year: { price: 2020, pricePerMonth: 168, label: '2,020₽ за год', savings: 860 }
      },
      features: [
        'Всё из тарифа «Базовая защита»',
        'Уведомления родителям о рисках',
        'Повышенный уровень защиты',
        'Функции семейной безопасности',
        'Прозрачная настройка с согласием',
        'До 5 защищённых аккаунтов',
        'GPS-трекинг',
        'Родительский контроль',
        'Блокировка приложений'
      ],
      highlighted: true,
      badge: 'Популярный'
    }
  ];

  const handleSelectPlan = (planSlug: string) => {
    navigate(`/register?plan=${planSlug}&period=${selectedPeriod}`);
  };

  return (
    <section id="pricing" className="py-24 bg-white">
      <div className="max-w-7xl mx-auto px-6">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-slate-900 mb-4">
            Тарифы и режимы защиты
          </h2>
          <p className="text-xl text-slate-600 max-w-2xl mx-auto">
            Выберите подходящий уровень защиты для себя и своих близких
          </p>
        </div>

        {/* Выбор периода */}
        <div className="flex justify-center mb-12">
          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            <button
              onClick={() => setSelectedPeriod('month')}
              className={`px-6 py-2 rounded-lg font-medium transition ${
                selectedPeriod === 'month'
                  ? 'bg-white text-slate-900 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              1 месяц
            </button>
            <button
              onClick={() => setSelectedPeriod('6months')}
              className={`px-6 py-2 rounded-lg font-medium transition ${
                selectedPeriod === '6months'
                  ? 'bg-white text-slate-900 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              6 месяцев
            </button>
            <button
              onClick={() => setSelectedPeriod('year')}
              className={`px-6 py-2 rounded-lg font-medium transition ${
                selectedPeriod === 'year'
                  ? 'bg-white text-slate-900 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              1 год
            </button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-8 max-w-5xl mx-auto">
          {plans.map((plan, index) => {
            const currentPrice = plan.periodPrices[selectedPeriod];
            return (
              <div 
                key={index}
                className={`relative rounded-3xl p-8 ${
                  plan.highlighted 
                    ? 'bg-gradient-to-br from-cyan-500 to-blue-600 text-white shadow-2xl shadow-cyan-500/30 scale-105' 
                    : 'bg-slate-50 border-2 border-slate-200'
                }`}
              >
                {plan.badge && (
                  <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-amber-400 text-slate-900 px-4 py-1 rounded-full text-sm shadow-lg font-semibold">
                    {plan.badge}
                  </div>
                )}

                <div className={`w-14 h-14 rounded-2xl flex items-center justify-center mb-4 ${
                  plan.highlighted ? 'bg-white/20' : 'bg-gradient-to-br from-cyan-500 to-blue-600'
                }`}>
                  <plan.icon className="w-7 h-7 text-white" strokeWidth={2} />
                </div>

                <h3 className={`text-2xl mb-2 ${plan.highlighted ? 'text-white' : 'text-slate-900'}`}>
                  {plan.name}
                </h3>
                
                <p className={`mb-6 ${plan.highlighted ? 'text-cyan-50' : 'text-slate-600'}`}>
                  {plan.description}
                </p>

                <div className="mb-6">
                  <div className="flex items-baseline gap-1 mb-1">
                    <span className={`text-5xl font-bold ${plan.highlighted ? 'text-white' : 'text-slate-900'}`}>
                      {currentPrice.price.toLocaleString('ru-RU')}
                    </span>
                    <span className={`text-xl ${plan.highlighted ? 'text-cyan-50' : 'text-slate-600'}`}>
                      ₽
                    </span>
                  </div>
                  {currentPrice.pricePerMonth && (
                    <p className={`text-sm ${plan.highlighted ? 'text-cyan-50' : 'text-slate-500'}`}>
                      {currentPrice.pricePerMonth}₽/мес
                    </p>
                  )}
                  {currentPrice.savings && (
                    <p className={`text-xs mt-1 ${plan.highlighted ? 'text-green-200' : 'text-green-600'}`}>
                      Экономия {currentPrice.savings}₽
                    </p>
                  )}
                </div>

                <Button 
                  onClick={() => handleSelectPlan(plan.slug)}
                  className={`w-full py-6 rounded-xl mb-8 ${
                    plan.highlighted 
                      ? 'bg-white text-cyan-600 hover:bg-cyan-50' 
                      : 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white hover:from-cyan-600 hover:to-blue-700'
                  }`}
                >
                  Выбрать тариф
                </Button>

                <div className="space-y-4">
                  {plan.features.map((feature, fIndex) => (
                    <div key={fIndex} className="flex items-start gap-3">
                      <div className={`w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 ${
                        plan.highlighted ? 'bg-white/20' : 'bg-cyan-100'
                      }`}>
                        <Check className={`w-3 h-3 ${plan.highlighted ? 'text-white' : 'text-cyan-600'}`} strokeWidth={3} />
                      </div>
                      <span className={`text-sm leading-relaxed ${plan.highlighted ? 'text-cyan-50' : 'text-slate-600'}`}>
                        {feature}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        <p className="text-center text-slate-500 mt-8 text-sm">
          Первые 14 дней — бесплатно. Отмените в любой момент без объяснений
        </p>
      </div>
    </section>
  );
}
