import { Shield, ArrowRight, Play } from 'lucide-react';
import { Button } from './ui/button';
import { TeleSafeIllustration } from './TeleSafeIllustration';

export function Hero() {
  const scrollToSection = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <section className="relative overflow-hidden">
      {/* Header/Nav */}
      <header className="absolute top-0 left-0 right-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-10 h-10 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-xl flex items-center justify-center">
              <Shield className="w-6 h-6 text-white" strokeWidth={2.5} />
            </div>
            <span className="text-xl text-slate-900">TeleSafe</span>
          </div>
          <nav className="hidden md:flex gap-8">
            <button onClick={() => scrollToSection('how-it-works')} className="text-slate-600 hover:text-slate-900 transition-colors">Как работает</button>
            <button onClick={() => scrollToSection('pricing')} className="text-slate-600 hover:text-slate-900 transition-colors">Тарифы</button>
            <button onClick={() => scrollToSection('faq')} className="text-slate-600 hover:text-slate-900 transition-colors">Вопросы</button>
          </nav>
        </div>
      </header>

      {/* Hero Content */}
      <div className="max-w-7xl mx-auto px-6 pt-32 pb-24 md:pt-40 md:pb-32">
        <div className="grid md:grid-cols-2 gap-12 items-center">
          {/* Left Column */}
          <div>
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-50 rounded-full mb-6">
              <div className="w-2 h-2 bg-cyan-500 rounded-full animate-pulse"></div>
              <span className="text-sm text-cyan-700">Умная защита на основе ИИ</span>
            </div>
            
            <h1 className="text-5xl md:text-6xl text-slate-900 mb-6">
              TeleSafe — умная защита в Telegram
            </h1>
            
            <p className="text-xl text-slate-600 mb-8 leading-relaxed">
              Искусственный интеллект помогает вовремя распознать мошенников, опасные файлы и подозрительные предложения
            </p>

            <div className="flex flex-col sm:flex-row gap-4">
              <Button 
                size="lg" 
                className="bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white px-8 py-6 rounded-xl shadow-lg shadow-cyan-500/30 transition-all"
                onClick={() => scrollToSection('pricing')}
              >
                Включить защиту
                <ArrowRight className="w-5 h-5 ml-2" />
              </Button>
              
              <Button 
                size="lg" 
                variant="outline" 
                className="border-2 border-slate-200 hover:border-slate-300 px-8 py-6 rounded-xl"
                onClick={() => scrollToSection('how-it-works')}
              >
                <Play className="w-5 h-5 mr-2" />
                Как это работает
              </Button>
            </div>

            {/* Trust Indicators */}
            <div className="mt-12 flex items-center gap-8">
              <div>
                <div className="text-3xl text-slate-900 mb-1">10K+</div>
                <div className="text-sm text-slate-500">Защищённых пользователей</div>
              </div>
              <div className="w-px h-12 bg-slate-200"></div>
              <div>
                <div className="text-3xl text-slate-900 mb-1">50K+</div>
                <div className="text-sm text-slate-500">Обнаруженных угроз</div>
              </div>
            </div>
          </div>

          {/* Right Column - Image */}
          <div className="relative">
            <TeleSafeIllustration />
            
            {/* Decorative Elements */}
            <div className="absolute -top-6 -right-6 w-72 h-72 bg-gradient-to-br from-cyan-200/40 to-blue-200/40 rounded-full blur-3xl -z-10"></div>
            <div className="absolute -bottom-6 -left-6 w-72 h-72 bg-gradient-to-br from-blue-200/40 to-cyan-200/40 rounded-full blur-3xl -z-10"></div>
          </div>
        </div>
      </div>
    </section>
  );
}