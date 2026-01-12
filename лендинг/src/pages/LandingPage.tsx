import { Hero } from '../components/Hero';
import { HowItWorks } from '../components/HowItWorks';
import { WhatWeDetect } from '../components/WhatWeDetect';
import { Pricing } from '../components/Pricing';
import { AISecurity } from '../components/AISecurity';
import { WhyTeleSafe } from '../components/WhyTeleSafe';
import { FAQ } from '../components/FAQ';
import { FinalCTA } from '../components/FinalCTA';
import { Footer } from '../components/Footer';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Link } from 'react-router-dom';
import { User, LogOut } from 'lucide-react';

export default function LandingPage() {
  const { isAuthenticated, user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      {/* Navigation Bar */}
      <nav className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-16 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold">TeleSafe</h1>
          </div>
          <div className="flex items-center gap-4">
            {isAuthenticated ? (
              <>
                <span className="text-sm text-muted-foreground">
                  {user?.email}
                </span>
                <Button variant="ghost" asChild>
                  <Link to="/dashboard">
                    <User className="mr-2 h-4 w-4" />
                    Личный кабинет
                  </Link>
                </Button>
                <Button variant="outline" onClick={logout}>
                  <LogOut className="mr-2 h-4 w-4" />
                  Выйти
                </Button>
              </>
            ) : (
              <>
                <Button variant="ghost" asChild>
                  <Link to="/login">Войти</Link>
                </Button>
                <Button asChild>
                  <Link to="/register">Регистрация</Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </nav>

      <Hero />
      <HowItWorks />
      <WhatWeDetect />
      <Pricing />
      <AISecurity />
      <WhyTeleSafe />
      <FAQ />
      <FinalCTA />
      <Footer />
    </div>
  );
}

