import { useState, useEffect } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { toast } from 'sonner';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { AuthLayout } from './AuthLayout';
import { Mail, KeyRound, UserRound, Shield, Sparkles, Check } from 'lucide-react';
import { api, Plan } from '../../lib/api';

export function RegisterForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState<string>('basic');
  const [selectedPeriod, setSelectedPeriod] = useState<'month' | '6months' | 'year'>('6months');
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loadingPlans, setLoadingPlans] = useState(true);
  const [searchParams] = useSearchParams();
  const { register } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    // Загружаем тарифы
    api.getPlans()
      .then(({ plans }) => {
        setPlans(plans);
        
        // Получаем параметры из URL
        const planFromUrl = searchParams.get('plan');
        const periodFromUrl = searchParams.get('period') as 'month' | '6months' | 'year';
        
        if (planFromUrl && ['basic', 'family'].includes(planFromUrl)) {
          setSelectedPlan(planFromUrl);
        }
        if (periodFromUrl && ['month', '6months', 'year'].includes(periodFromUrl)) {
          setSelectedPeriod(periodFromUrl);
        }
      })
      .catch(() => {
        toast.error('Не удалось загрузить тарифы');
      })
      .finally(() => {
        setLoadingPlans(false);
      });
  }, [searchParams]);

  const currentPlan = plans.find(p => p.slug === selectedPlan);
  const getPrice = () => {
    if (!currentPlan) return 0;
    switch (selectedPeriod) {
      case 'month': return currentPlan.price_month;
      case '6months': return currentPlan.price_6months;
      case 'year': return currentPlan.price_year;
      default: return currentPlan.price_month;
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (password !== confirmPassword) {
      toast.error('Пароли не совпадают');
      return;
    }

    if (password.length < 6) {
      toast.error('Пароль должен содержать минимум 6 символов');
      return;
    }

    if (!selectedPlan) {
      toast.error('Выберите тариф');
      return;
    }

    setLoading(true);

    try {
      const response = await register(email, password, name || undefined, selectedPlan, selectedPeriod);
      toast.success('Регистрация выполнена успешно!');
      
      // Перенаправляем на страницу оплаты
      if (response.subscription) {
        navigate(`/payment/${response.subscription.id}`);
      } else {
        navigate('/dashboard');
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Ошибка регистрации');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      title="Создаём ваш аккаунт TeleSafe"
      subtitle="Полный доступ к личному кабинету, аналитике и настройкам безопасности."
      accent="Регистрация"
    >
      <div className="p-8 lg:p-10">
        <div className="mb-8 flex items-start justify-between gap-4">
          <div className="space-y-2">
            <p className="text-sm font-semibold text-cyan-700">Новый профиль</p>
            <h2 className="text-3xl font-semibold text-slate-900">Регистрация</h2>
            <p className="text-sm text-slate-600">
              Пара минут — и вы внутри. Минимум полей, максимум удобства.
            </p>
          </div>
          <div className="hidden items-center gap-2 rounded-full bg-slate-100 px-4 py-2 text-xs text-slate-700 shadow-sm sm:flex">
            <Sparkles className="h-4 w-4 text-cyan-600" />
            Готово к продакшену
          </div>
        </div>

        <div className="mb-6 grid gap-3 sm:grid-cols-2">
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
            <Shield className="h-4 w-4 text-cyan-600" />
            Хэшированные пароли
          </div>
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
            <Sparkles className="h-4 w-4 text-cyan-600" />
            JWT и авто-логин
          </div>
        </div>

        {loadingPlans ? (
          <div className="text-center py-8">Загрузка тарифов...</div>
        ) : (
          <>
            {/* Выбор тарифа */}
            <div className="space-y-4 mb-6">
              <Label>Выберите тариф</Label>
              <div className="grid grid-cols-2 gap-4">
                {plans.map((plan) => (
                  <div
                    key={plan.slug}
                    onClick={() => setSelectedPlan(plan.slug)}
                    className={`p-4 border-2 rounded-lg cursor-pointer transition ${
                      selectedPlan === plan.slug
                        ? 'border-cyan-600 bg-cyan-50'
                        : 'border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="font-semibold">{plan.name}</h3>
                      {selectedPlan === plan.slug && (
                        <Check className="h-5 w-5 text-cyan-600" />
                      )}
                    </div>
                    <p className="text-sm text-slate-600">{plan.description}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Выбор периода */}
            <div className="space-y-2 mb-6">
              <Label>Период подписки</Label>
              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedPeriod('month')}
                  className={`p-3 rounded-lg border-2 transition ${
                    selectedPeriod === 'month'
                      ? 'border-cyan-600 bg-cyan-50'
                      : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="font-semibold">1 месяц</div>
                  <div className="text-sm text-slate-600">
                    {currentPlan?.price_month}₽
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedPeriod('6months')}
                  className={`p-3 rounded-lg border-2 transition ${
                    selectedPeriod === '6months'
                      ? 'border-cyan-600 bg-cyan-50'
                      : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="font-semibold">6 месяцев</div>
                  <div className="text-sm text-slate-600">
                    {currentPlan?.price_6months}₽
                  </div>
                  <div className="text-xs text-green-600">Экономия</div>
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedPeriod('year')}
                  className={`p-3 rounded-lg border-2 transition ${
                    selectedPeriod === 'year'
                      ? 'border-cyan-600 bg-cyan-50'
                      : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="font-semibold">1 год</div>
                  <div className="text-sm text-slate-600">
                    {currentPlan?.price_year}₽
                  </div>
                  <div className="text-xs text-green-600">Макс. экономия</div>
                </button>
              </div>
            </div>

            {/* Итоговая стоимость */}
            <div className="p-4 bg-slate-50 rounded-lg mb-6">
              <div className="flex justify-between items-center">
                <span className="text-slate-600">Итого к оплате:</span>
                <span className="text-2xl font-bold text-slate-900">
                  {getPrice().toLocaleString('ru-RU')}₽
                </span>
              </div>
            </div>
          </>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="space-y-2">
            <Label htmlFor="name">Имя (необязательно)</Label>
            <div className="relative">
              <UserRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                id="name"
                type="text"
                className="pl-9"
                placeholder="Ваше имя"
                value={name}
                onChange={(e) => setName(e.target.value)}
                disabled={loading || loadingPlans}
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                id="email"
                type="email"
                className="pl-9"
                placeholder="your@email.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                disabled={loading}
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="password">Пароль</Label>
            <div className="relative">
              <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                id="password"
                type="password"
                className="pl-9"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                disabled={loading}
                minLength={6}
              />
            </div>
            <p className="text-xs text-slate-500">Минимум 6 символов, можно добавить цифры и символы.</p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="confirmPassword">Подтвердите пароль</Label>
            <div className="relative">
              <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                id="confirmPassword"
                type="password"
                className="pl-9"
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
                disabled={loading}
                minLength={6}
              />
            </div>
          </div>

          <Button
            type="submit"
            className="w-full bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow-lg shadow-cyan-500/30 transition-all hover:shadow-xl"
            disabled={loading || loadingPlans}
          >
            {loading ? 'Регистрация...' : `Зарегистрироваться и перейти к оплате (${getPrice().toLocaleString('ru-RU')}₽)`}
          </Button>

          <div className="text-center text-sm text-slate-500">
            Уже есть аккаунт?{' '}
            <Link to="/login" className="text-cyan-700 hover:underline">
              Войти
            </Link>
          </div>
        </form>
      </div>
    </AuthLayout>
  );
}

