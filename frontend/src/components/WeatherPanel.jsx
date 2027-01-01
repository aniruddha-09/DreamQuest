import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Cloud, Sun, Moon, Tent, Clock } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

const weatherEmoji = {
  clear: '☀️', cloudy: '☁️', rain: '🌧️', storm: '⛈️', snow: '❄️',
  fog: '🌫️', wind: '💨', heat_wave: '🔥', blizzard: '🌨️', magical_aurora: '✨',
};

const timeEmoji = {
  dawn: '🌅', morning: '🌤️', afternoon: '☀️', evening: '🌆', night: '🌙',
};

export default function WeatherPanel() {
  const { activeSession, weather, setWeather } = useStore();
  const [resting, setResting] = useState(false);

  const load = async () => {
    if (!activeSession) return;
    try {
      const data = await api.getWeather(activeSession.id);
      setWeather(data);
    } catch (e) {
      toast.error(e.message);
    }
  };

  useEffect(() => { load(); }, [activeSession?.id]);

  const handleRest = async () => {
    setResting(true);
    try {
      const result = await api.rest(activeSession.id);
      toast.success(`Rested — healed ${result.healed} HP`);
      if (result.time) setWeather(result.time);
    } catch (e) {
      toast.error(e.message);
    }
    setResting(false);
  };

  if (!weather) return <div className="text-center text-gray-400 py-8">Loading weather...</div>;

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
        <Cloud size={20} /> Weather & Time
      </h3>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="bg-gradient-to-br from-indigo-900/30 to-gray-900/40 border border-indigo-500/20 rounded-lg p-4"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-3xl">{weatherEmoji[weather.weather] || '🌤️'}</span>
            <div>
              <div className="text-white font-medium capitalize">{weather.weather?.replace('_', ' ')}</div>
              <div className="text-xs text-gray-400 flex items-center gap-1">
                <Clock size={10} />
                <span className="capitalize">{weather.time_of_day}</span>
                <span>{timeEmoji[weather.time_of_day] || ''}</span>
              </div>
            </div>
          </div>
          <div className="text-right text-xs text-gray-400">
            <div>Hour: {weather.hour ?? '?'}</div>
            <div>Day: {weather.day ?? 1}</div>
          </div>
        </div>

        {weather.is_blood_moon && (
          <div className="mt-2 text-xs text-red-400 bg-red-900/20 rounded px-2 py-1">
            🌑 Blood Moon — enemies are stronger!
          </div>
        )}
        {weather.is_magical_aurora && (
          <div className="mt-2 text-xs text-purple-400 bg-purple-900/20 rounded px-2 py-1">
            ✨ Magical Aurora — spells are amplified!
          </div>
        )}

        {weather.modifiers && (
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
            {weather.modifiers.attack_mod !== undefined && weather.modifiers.attack_mod !== 0 && (
              <div className="text-gray-400">
                Attack: <span className={weather.modifiers.attack_mod > 0 ? 'text-green-400' : 'text-red-400'}>
                  {weather.modifiers.attack_mod > 0 ? '+' : ''}{weather.modifiers.attack_mod}
                </span>
              </div>
            )}
            {weather.modifiers.defense_mod !== undefined && weather.modifiers.defense_mod !== 0 && (
              <div className="text-gray-400">
                Defense: <span className={weather.modifiers.defense_mod > 0 ? 'text-green-400' : 'text-red-400'}>
                  {weather.modifiers.defense_mod > 0 ? '+' : ''}{weather.modifiers.defense_mod}
                </span>
              </div>
            )}
            {weather.modifiers.visibility !== undefined && (
              <div className="text-gray-400">Visibility: {weather.modifiers.visibility}</div>
            )}
          </div>
        )}
      </motion.div>

      <button
        onClick={handleRest}
        disabled={resting}
        className="w-full py-2 rounded-lg bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 transition disabled:opacity-50 flex items-center justify-center gap-2 text-sm"
      >
        <Tent size={16} />
        {resting ? 'Resting...' : 'Rest (8 hours)'}
      </button>
    </div>
  );
}
