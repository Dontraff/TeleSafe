import { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Shield, Sparkles, Lock, CheckCircle2 } from 'lucide-react';

type AuthLayoutProps = {
  title: string;
  subtitle: string;
  children: ReactNode;
  accent?: string;
};

/**
 * Общий лайаут для страниц входа и регистрации с красивым фоном и промо-блоком.
 */
export function AuthLayout({
  title,
  subtitle,
  children,
  accent = 'TeleSafe',
}: AuthLayoutProps) {
  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-950 text-white">
      {/* Фоновая подсветка */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(34,211,238,0.2),transparent_45%),radial-gradient(circle_at_80%_0%,rgba(59,130,246,0.25),transparent_40%),radial-gradient(circle_at_70%_80%,rgba(236,72,153,0.12),transparent_35%)]" />
        <div className="absolute inset-x-10 top-10 h-72 rounded-full bg-cyan-500/10 blur-3xl" />
        <div className="absolute inset-x-0 bottom-[-120px] h-80 bg-gradient-to-t from-slate-950 via-transparent to-transparent" />
      </div>

      <div className="relative z-10 mx-auto flex max-w-6xl flex-col gap-10 px-6 py-10 lg:py-16">
        <header className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 via-blue-500 to-blue-700 shadow-lg shadow-cyan-500/40">
              <Shield className="h-5 w-5 text-white" strokeWidth={2.3} />
            </div>
            <div>
              <p className="text-lg font-semibold text-white">TeleSafe</p>
              <p className="text-xs text-slate-300/80">AI Security Landing</p>
            </div>
          </Link>

          <div className="hidden items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-100 backdrop-blur-sm sm:flex">
            <Sparkles className="h-4 w-4 text-cyan-300" />
            <span>Защита 24/7 • {accent}</span>
          </div>
        </header>

        <div className="grid gap-8 lg:grid-cols-[1.1fr_0.95fr]">
          {/* Левая промо-панель */}
          <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-cyan-500/15 via-blue-700/20 to-slate-900/40 p-8 shadow-2xl shadow-cyan-500/20 backdrop-blur-xl lg:p-10">
            <div className="absolute right-10 top-10 h-24 w-24 rounded-full bg-white/10 blur-3xl" />
            <div className="absolute left-[-40px] bottom-[-40px] h-48 w-48 rounded-full bg-cyan-400/20 blur-3xl" />

            <div className="relative z-10 flex flex-col gap-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/10 px-4 py-2 text-xs uppercase tracking-wide text-cyan-50">
                <Lock className="h-4 w-4 text-cyan-200" />
                AI Protection
              </div>

              <div className="space-y-3">
                <h1 className="text-4xl font-semibold leading-tight text-white lg:text-5xl">
                  {title}
                </h1>
                <p className="max-w-2xl text-lg text-slate-200/90">{subtitle}</p>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                {[
                  {
                    icon: Shield,
                    title: 'Многоуровневая защита',
                    desc: 'Хранение паролей с хэшированием и токены JWT',
                  },
                  {
                    icon: CheckCircle2,
                    title: 'Готово к продакшену',
                    desc: 'Валидация, обработка ошибок и логирование',
                  },
                  {
                    icon: Sparkles,
                    title: 'Удобный опыт',
                    desc: 'Мгновенные тосты, плавные анимации и респонсив',
                  },
                  {
                    icon: Lock,
                    title: 'Чистый UI',
                    desc: 'Стекло, градиенты и фокус на форме',
                  },
                ].map((item) => (
                  <div
                    key={item.title}
                    className="group flex gap-3 rounded-2xl border border-white/10 bg-white/5 p-4 transition-all duration-200 hover:border-cyan-200/60 hover:bg-white/10 hover:shadow-lg hover:shadow-cyan-500/20"
                  >
                    <div className="mt-1 rounded-xl bg-white/10 p-2 text-cyan-200">
                      <item.icon className="h-5 w-5" />
                    </div>
                    <div className="space-y-1">
                      <p className="font-medium text-white">{item.title}</p>
                      <p className="text-sm text-slate-200/80">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Правая колонка с формой */}
          <div className="relative">
            <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-white/30 via-white/10 to-white/0 blur-2xl" />
            <div className="relative z-10 rounded-3xl border border-white/15 bg-white shadow-2xl shadow-cyan-500/20 drop-shadow-2xl">
              {children}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

