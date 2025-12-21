import { useState } from 'react';
import { ParentDashboard } from './components/ParentDashboard';
import { ChildProfile } from './components/ChildProfile';
import { RulesSettings } from './components/RulesSettings';
import { NotificationsScreen } from './components/NotificationsScreen';
import { ChildLauncher } from './components/ChildLauncher';
import { LockScreen } from './components/LockScreen';
import { User, Baby } from 'lucide-react';

type Screen = 'parent-dashboard' | 'child-profile' | 'rules' | 'notifications' | 'child-launcher' | 'lock-screen';

export default function App() {
  const [currentScreen, setCurrentScreen] = useState<Screen>('parent-dashboard');
  const [showModeSwitcher, setShowModeSwitcher] = useState(true);

  const renderScreen = () => {
    switch (currentScreen) {
      case 'parent-dashboard':
        return <ParentDashboard onNavigate={setCurrentScreen} />;
      case 'child-profile':
        return <ChildProfile onBack={() => setCurrentScreen('parent-dashboard')} />;
      case 'rules':
        return <RulesSettings onBack={() => setCurrentScreen('parent-dashboard')} />;
      case 'notifications':
        return <NotificationsScreen onBack={() => setCurrentScreen('parent-dashboard')} />;
      case 'child-launcher':
        return <ChildLauncher onShowLockScreen={() => setCurrentScreen('lock-screen')} />;
      case 'lock-screen':
        return <LockScreen onRequestTime={() => console.log('Time requested')} />;
      default:
        return <ParentDashboard onNavigate={setCurrentScreen} />;
    }
  };

  return (
    <div className="size-full bg-gradient-to-br from-gray-100 to-gray-200">
      {/* Mobile Frame */}
      <div className="h-full max-w-md mx-auto bg-white relative overflow-hidden shadow-2xl">
        <div className="h-full overflow-y-auto">
          {renderScreen()}
        </div>
        
        {/* Mode Switcher (Demo Tool) */}
        {showModeSwitcher && (
          <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 bg-white rounded-full shadow-2xl p-1 border border-gray-200 animate-in fade-in slide-in-from-top-2 duration-300">
            <div className="flex gap-1">
              <button
                onClick={() => setCurrentScreen('parent-dashboard')}
                className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all ${
                  currentScreen.startsWith('parent') || currentScreen.startsWith('child-profile') || currentScreen.startsWith('rules') || currentScreen.startsWith('notifications')
                    ? 'bg-blue-600 text-white shadow-lg'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <User className="w-4 h-4" />
                Родитель
              </button>
              <button
                onClick={() => setCurrentScreen('child-launcher')}
                className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all ${
                  currentScreen === 'child-launcher' || currentScreen === 'lock-screen'
                    ? 'bg-purple-600 text-white shadow-lg'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <Baby className="w-4 h-4" />
                Ребёнок
              </button>
            </div>
          </div>
        )}

        {/* Toggle Switcher Button */}
        <button
          onClick={() => setShowModeSwitcher(!showModeSwitcher)}
          className="fixed top-4 right-4 z-50 w-8 h-8 bg-gray-800 bg-opacity-50 backdrop-blur text-white rounded-full flex items-center justify-center text-xs hover:bg-opacity-70 transition-all"
        >
          {showModeSwitcher ? '✕' : '☰'}
        </button>
      </div>
    </div>
  );
}