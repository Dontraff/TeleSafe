import { useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { toast } from 'sonner';
import { useNavigate, Link } from 'react-router-dom';
import { AuthLayout } from './AuthLayout';
import { Mail, KeyRound, Sparkles, ShieldCheck } from 'lucide-react';

export function LoginForm() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      await login(email, password);
      toast.success('Вход выполнен успешно!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Ошибка входа');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      title="С возвращением в TeleSafe"
      subtitle="Заходим в личный кабинет с максимальной безопасностью и приятным интерфейсом."
      accent="Вход"
    >
      <div className="p-8 lg:p-10">
        <div className="mb-8 flex items-start justify-between gap-4">
          <div className="space-y-2">
            <p className="text-sm font-semibold text-cyan-700">Доступ к кабинету</p>
            <h2 className="text-3xl font-semibold text-slate-900">Вход</h2>
            <p className="text-sm text-slate-600">
              Продолжаем работу с вашими настройками и аналитикой.
            </p>
          </div>
          <div className="hidden items-center gap-2 rounded-full bg-slate-100 px-4 py-2 text-xs text-slate-700 shadow-sm sm:flex">
            <Sparkles className="h-4 w-4 text-cyan-600" />
            Поддержка 24/7
          </div>
        </div>

        <div className="mb-6 grid gap-3 sm:grid-cols-2">
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
            <ShieldCheck className="h-4 w-4 text-cyan-600" />
            JWT + хэшированные пароли
          </div>
          <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700">
            <Sparkles className="h-4 w-4 text-cyan-600" />
            Тосты и плавные анимации
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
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
              />
            </div>
          </div>

          <Button
            type="submit"
            className="w-full bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow-lg shadow-cyan-500/30 transition-all hover:shadow-xl"
            disabled={loading}
          >
            {loading ? 'Вход...' : 'Войти'}
          </Button>

          <div className="text-center text-sm text-slate-500">
            Нет аккаунта?{' '}
            <Link to="/register" className="text-cyan-700 hover:underline">
              Зарегистрироваться
            </Link>
          </div>
        </form>
      </div>
    </AuthLayout>
  );
}

