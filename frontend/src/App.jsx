import React, { useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import useStore from './store';
import { getMe, getGameConfig } from './api';
import Navbar from './components/Navbar';
import LoginPage from './pages/LoginPage';
import Dashboard from './pages/Dashboard';
import CharacterCreator from './pages/CharacterCreator';
import GameSession from './pages/GameSession';
import LeaderboardPage from './pages/LeaderboardPage';
import GuildPage from './pages/GuildPage';
import TradingPage from './pages/TradingPage';
import AnalyticsPage from './pages/AnalyticsPage';

function ProtectedRoute({ children }) {
  const token = useStore((s) => s.token);
  return token ? children : <Navigate to="/login" />;
}

export default function App() {
  const { token, setAuth, setGameConfig } = useStore();

  useEffect(() => {
    if (token) {
      getMe().then((u) => useStore.getState().setAuth(u, token)).catch(() => useStore.getState().logout());
    }
    getGameConfig().then(setGameConfig).catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-b from-shadow via-gray-900 to-shadow">
      <Toaster position="top-right" toastOptions={{ style: { background: '#1f2937', color: '#f3f4f6', border: '1px solid #374151' } }} />
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-6">
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/create" element={<ProtectedRoute><CharacterCreator /></ProtectedRoute>} />
          <Route path="/play/:sessionId" element={<ProtectedRoute><GameSession /></ProtectedRoute>} />
          <Route path="/leaderboard" element={<LeaderboardPage />} />
          <Route path="/guilds" element={<ProtectedRoute><GuildPage /></ProtectedRoute>} />
          <Route path="/trading" element={<ProtectedRoute><TradingPage /></ProtectedRoute>} />
          <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
        </Routes>
      </main>
    </div>
  );
}
