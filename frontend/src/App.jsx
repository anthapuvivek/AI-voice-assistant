// App.jsx
import React, { useEffect, useState } from 'react';
import { Login } from './pages/login';
import { Dashboard } from './pages/dashboard';
import { Calls } from './pages/calls';
import { KnowledgeBase } from './pages/knowledgebase';
import { Departments } from './pages/departments';
import { Sandbox } from './pages/sandbox';
import { chatService } from './services/chatservice';
import { Toaster } from 'react-hot-toast';
import { 
  LayoutDashboard, 
  PhoneCall, 
  Database, 
  Building, 
  Mic, 
  LogOut, 
  User, 
  Sparkles 
} from 'lucide-react';

function App() {
  const [token, setToken] = useState(localStorage.getItem('admin_token'));
  const [activeTab, setActiveTab] = useState('dashboard');
  const [adminUser, setAdminUser] = useState(null);

  const fetchAdminDetails = async () => {
    if (!token) return;
    try {
      const res = await chatService.getMe();
      setAdminUser(res);
    } catch {
      handleLogout();
    }
  };

  useEffect(() => {
    if (token) {
      fetchAdminDetails();
    }
  }, [token]);

  const handleLoginSuccess = () => {
    setToken(localStorage.getItem('admin_token'));
    setActiveTab('dashboard');
  };

  const handleLogout = () => {
    chatService.logout();
    setToken(null);
    setAdminUser(null);
  };

  // If not authenticated, render Login Page
  if (!token) {
    return (
      <>
        <Login onLoginSuccess={handleLoginSuccess} />
        <Toaster position="top-right" reverseOrder={false} />
      </>
    );
  }

  // Sidebar Menu Items
  const menuItems = [
    { id: 'dashboard', name: 'Dashboard', icon: LayoutDashboard },
    { id: 'calls', name: 'Call History', icon: PhoneCall },
    { id: 'kb', name: 'Knowledge Base', icon: Database },
    { id: 'departments', name: 'Departments', icon: Building },
    { id: 'sandbox', name: 'Voice Sandbox', icon: Mic },
  ];

  // Render the current view according to active tab selection
  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard />;
      case 'calls':
        return <Calls />;
      case 'kb':
        return <KnowledgeBase />;
      case 'departments':
        return <Departments />;
      case 'sandbox':
        return <Sandbox />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex overflow-hidden">
      {/* Sidebar Navigation */}
      <aside className="w-64 glass border-r border-slate-800/80 flex flex-col justify-between shrink-0">
        <div>
          {/* Logo Brand */}
          <div className="h-20 flex items-center px-6 border-b border-slate-800/80 gap-3">
            <div className="p-2 bg-gradient-to-tr from-violet-600 to-fuchsia-600 rounded-lg text-white">
              <Sparkles size={20} />
            </div>
            <div>
              <h1 className="text-sm font-black uppercase tracking-wider text-slate-50 leading-none">College AI</h1>
              <span className="text-[10px] text-violet-400 font-bold uppercase tracking-widest mt-1 block">Receptionist</span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="p-4 space-y-2.5">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`w-full flex items-center gap-3.5 px-4 py-3 rounded-lg text-sm font-semibold tracking-wide transition duration-200 select-none ${isActive ? 'bg-violet-600 text-white shadow-lg shadow-violet-950/40' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/30'}`}
                >
                  <Icon size={18} />
                  {item.name}
                </button>
              );
            })}
          </nav>
        </div>

        {/* User Account Info and Sign Out */}
        <div className="p-4 border-t border-slate-800/80 bg-slate-950/30">
          {adminUser && (
            <div className="flex items-center gap-3 mb-4 px-2">
              <div className="w-9 h-9 rounded-full bg-slate-800 border border-slate-700/50 flex items-center justify-center text-violet-400">
                <User size={18} />
              </div>
              <div className="overflow-hidden">
                <p className="text-xs font-bold text-slate-200 truncate">{adminUser.username}</p>
                <p className="text-[9px] text-slate-400 uppercase tracking-widest font-black mt-0.5">{adminUser.role}</p>
              </div>
            </div>
          )}
          
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3.5 px-4 py-3 rounded-lg text-sm font-semibold tracking-wide text-rose-400 hover:bg-rose-500/10 transition select-none"
          >
            <LogOut size={18} />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Panel Content Container */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Main Panel Header */}
        <header className="h-20 border-b border-slate-800/80 px-8 flex items-center justify-between shrink-0 glass bg-slate-950/20">
          <div>
            <h2 className="text-lg font-bold text-slate-100 uppercase tracking-wide">
              {menuItems.find((m) => m.id === activeTab)?.name || 'Admin Console'}
            </h2>
          </div>
        </header>

        {/* Scrollable View Content */}
        <main className="flex-1 overflow-y-auto p-8">
          {renderContent()}
        </main>
      </div>

      <Toaster position="top-right" reverseOrder={false} />
    </div>
  );
}

export default App;
