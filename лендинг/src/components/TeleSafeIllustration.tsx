import { Shield, AlertTriangle, AlertCircle, Check } from 'lucide-react';

export function TeleSafeIllustration() {
  return (
    <div className="relative w-full h-full flex items-center justify-center">
      <svg 
        viewBox="0 0 400 600" 
        className="w-full h-auto max-w-md mx-auto drop-shadow-2xl"
        fill="none" 
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Phone Body - slight angle */}
        <g transform="rotate(-3 200 300)">
          {/* Phone Shadow */}
          <rect 
            x="70" 
            y="52" 
            width="260" 
            height="496" 
            rx="36" 
            fill="url(#shadowGradient)" 
            opacity="0.2"
          />
          
          {/* Phone Outline */}
          <rect 
            x="65" 
            y="45" 
            width="260" 
            height="496" 
            rx="36" 
            fill="url(#phoneGradient)" 
            stroke="#cbd5e1"
            strokeWidth="2"
          />
          
          {/* Phone Inner Border */}
          <rect 
            x="75" 
            y="55" 
            width="240" 
            height="476" 
            rx="28" 
            fill="white"
          />
          
          {/* Top Notch */}
          <rect 
            x="155" 
            y="60" 
            width="80" 
            height="20" 
            rx="10" 
            fill="#f1f5f9"
          />
          
          {/* Screen Area */}
          <rect 
            x="85" 
            y="90" 
            width="220" 
            height="420" 
            rx="20" 
            fill="#f8fafc"
          />

          {/* Chat Header */}
          <g>
            <rect x="85" y="90" width="220" height="50" rx="20" rxOnly="true" fill="white"/>
            <text x="105" y="120" className="fill-slate-800" fontSize="16" fontWeight="600">Сообщения</text>
            <circle cx="280" cy="115" r="4" fill="#22c55e"/>
          </g>

          {/* Chat Bubbles */}
          
          {/* Message 1 - Safe (Green Shield) */}
          <g transform="translate(95, 160)">
            <rect 
              x="0" 
              y="0" 
              width="180" 
              height="50" 
              rx="16" 
              fill="#f0f9ff"
              stroke="#bae6fd"
              strokeWidth="1.5"
            />
            <line x1="10" y1="18" x2="100" y2="18" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="28" x2="70" y2="28" stroke="#e2e8f0" strokeWidth="2" strokeLinecap="round"/>
            
            {/* Green Shield - Safe */}
            <circle cx="160" cy="25" r="14" fill="#dcfce7" stroke="#22c55e" strokeWidth="2"/>
            <svg x="152" y="17" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <path d="m9 12 2 2 4-4"/>
            </svg>
          </g>

          {/* Message 2 - Safe (Green Shield) */}
          <g transform="translate(115, 225)">
            <rect 
              x="0" 
              y="0" 
              width="160" 
              height="45" 
              rx="16" 
              fill="#f0f9ff"
              stroke="#bae6fd"
              strokeWidth="1.5"
            />
            <line x1="10" y1="16" x2="80" y2="16" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="26" x2="120" y2="26" stroke="#e2e8f0" strokeWidth="2" strokeLinecap="round"/>
            
            {/* Green Shield */}
            <circle cx="140" cy="22" r="14" fill="#dcfce7" stroke="#22c55e" strokeWidth="2"/>
            <svg x="132" y="14" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <path d="m9 12 2 2 4-4"/>
            </svg>
          </g>

          {/* Message 3 - Warning (Yellow Alert) */}
          <g transform="translate(95, 285)">
            <rect 
              x="0" 
              y="0" 
              width="190" 
              height="55" 
              rx="16" 
              fill="#fffbeb"
              stroke="#fde68a"
              strokeWidth="2"
            />
            <line x1="10" y1="18" x2="110" y2="18" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="28" x2="140" y2="28" stroke="#e2e8f0" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="38" x2="90" y2="38" stroke="#fde68a" strokeWidth="2" strokeLinecap="round"/>
            
            {/* Yellow Warning Triangle */}
            <circle cx="170" cy="27" r="14" fill="#fef3c7" stroke="#f59e0b" strokeWidth="2"/>
            <svg x="162" y="19" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>
              <path d="M12 9v4"/>
              <path d="M12 17h.01"/>
            </svg>
          </g>

          {/* Message 4 - Danger (Red Alert) */}
          <g transform="translate(95, 355)">
            <rect 
              x="0" 
              y="0" 
              width="185" 
              height="60" 
              rx="16" 
              fill="#fef2f2"
              stroke="#fca5a5"
              strokeWidth="2"
            />
            <line x1="10" y1="16" x2="90" y2="16" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="26" x2="130" y2="26" stroke="#e2e8f0" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="36" x2="100" y2="36" stroke="#fca5a5" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="46" x2="70" y2="46" stroke="#fca5a5" strokeWidth="2" strokeLinecap="round"/>
            
            {/* Red Alert Circle */}
            <circle cx="165" cy="30" r="14" fill="#fee2e2" stroke="#ef4444" strokeWidth="2"/>
            <svg x="157" y="22" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10"/>
              <path d="M12 8v4"/>
              <path d="M12 16h.01"/>
            </svg>
          </g>

          {/* Message 5 - Safe (Green Shield) */}
          <g transform="translate(105, 430)">
            <rect 
              x="0" 
              y="0" 
              width="170" 
              height="50" 
              rx="16" 
              fill="#f0f9ff"
              stroke="#bae6fd"
              strokeWidth="1.5"
            />
            <line x1="10" y1="18" x2="120" y2="18" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
            <line x1="10" y1="28" x2="80" y2="28" stroke="#e2e8f0" strokeWidth="2" strokeLinecap="round"/>
            
            {/* Green Shield */}
            <circle cx="150" cy="25" r="14" fill="#dcfce7" stroke="#22c55e" strokeWidth="2"/>
            <svg x="142" y="17" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              <path d="m9 12 2 2 4-4"/>
            </svg>
          </g>

        </g>

        {/* Gradients */}
        <defs>
          <linearGradient id="phoneGradient" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#f1f5f9" />
            <stop offset="100%" stopColor="#e2e8f0" />
          </linearGradient>
          <linearGradient id="shadowGradient" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#64748b" stopOpacity="0" />
            <stop offset="100%" stopColor="#64748b" stopOpacity="0.3" />
          </linearGradient>
        </defs>
      </svg>

      {/* Floating AI Badge */}
      <div className="absolute -bottom-4 right-8 bg-gradient-to-r from-cyan-500 to-blue-600 text-white px-4 py-2 rounded-full shadow-lg shadow-cyan-500/30 flex items-center gap-2 animate-pulse">
        <div className="w-2 h-2 bg-white rounded-full"></div>
        <span className="text-sm">ИИ анализ</span>
      </div>

      {/* Legend */}
      <div className="absolute -bottom-20 left-0 right-0 flex justify-center gap-6 text-xs">
        <div className="flex items-center gap-1.5">
          <div className="w-4 h-4 bg-green-100 border-2 border-green-500 rounded-full flex items-center justify-center">
            <Check className="w-2.5 h-2.5 text-green-600" strokeWidth={3} />
          </div>
          <span className="text-slate-600">Безопасно</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-4 h-4 bg-yellow-100 border-2 border-yellow-500 rounded-full flex items-center justify-center">
            <AlertTriangle className="w-2.5 h-2.5 text-yellow-600" strokeWidth={3} />
          </div>
          <span className="text-slate-600">Подозрительно</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-4 h-4 bg-red-100 border-2 border-red-500 rounded-full flex items-center justify-center">
            <AlertCircle className="w-2.5 h-2.5 text-red-600" strokeWidth={3} />
          </div>
          <span className="text-slate-600">Опасно</span>
        </div>
      </div>
    </div>
  );
}
