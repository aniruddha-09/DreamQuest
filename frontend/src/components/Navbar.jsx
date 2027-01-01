import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Sword, Trophy, LogOut, User, Shield, ArrowLeftRight, BarChart3 } from 'lucide-react';
import useStore from '../store';

export default function Navbar() {
  const { user, logout } = useStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <nav className="bg-gray-900/95 border-b border-gray-800 backdrop-blur sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 text-gold font-quest text-xl font-bold hover:text-yellow-400 transition">
          <span className="text-2xl">🐉</span>
          DreamQuest
        </Link>

        <div className="flex items-center gap-4">
          <Link to="/leaderboard" className="flex items-center gap-1 text-gray-400 hover:text-gold transition text-sm">
            <Trophy size={16} />
            Leaderboard
          </Link>

          {user ? (
            <div className="flex items-center gap-3">
              <Link to="/" className="flex items-center gap-1 text-gray-400 hover:text-gold transition text-sm">
                <Sword size={16} />
                Play
              </Link>
              <Link to="/guilds" className="flex items-center gap-1 text-gray-400 hover:text-gold transition text-sm">
                <Shield size={16} />
                Guilds
              </Link>
              <Link to="/trading" className="flex items-center gap-1 text-gray-400 hover:text-gold transition text-sm">
                <ArrowLeftRight size={16} />
                Trade
              </Link>
              <Link to="/analytics" className="flex items-center gap-1 text-gray-400 hover:text-gold transition text-sm">
                <BarChart3 size={16} />
                Stats
              </Link>
              <span className="text-gray-500 text-sm flex items-center gap-1">
                <User size={14} />
                {user.username}
              </span>
              <button onClick={handleLogout} className="text-gray-500 hover:text-red-400 transition">
                <LogOut size={16} />
              </button>
            </div>
          ) : (
            <Link to="/login" className="btn-primary text-sm py-1">Login</Link>
          )}
        </div>
      </div>
    </nav>
  );
}
