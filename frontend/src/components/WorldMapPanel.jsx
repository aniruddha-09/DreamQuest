import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Map, Navigation, AlertTriangle, Skull, Eye, EyeOff } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

const hazardIcons = {
  high: '🔥', medium: '⚠️', low: '✦', none: '✧',
};

export default function WorldMapPanel() {
  const { activeSession, mapData, setMapData, setWeather } = useStore();
  const [travelling, setTravelling] = useState(null);
  const [travelResult, setTravelResult] = useState(null);

  const load = async () => {
    if (!activeSession) return;
    try {
      const data = await api.getMap(activeSession.id);
      setMapData(data);
    } catch (e) {
      toast.error(e.message);
    }
  };

  useEffect(() => { load(); }, [activeSession?.id]);

  const handleTravel = async (region) => {
    setTravelling(region);
    setTravelResult(null);
    try {
      const result = await api.travel(activeSession.id, region);
      setTravelResult(result);
      if (result.time) setWeather(result.time);
      if (result.encounter) toast('⚔️ Random encounter!', { icon: '⚔️' });
      if (result.boss) toast('💀 Boss encounter!', { icon: '💀' });
      await load();
    } catch (e) {
      toast.error(e.message);
    }
    setTravelling(null);
  };

  if (!mapData) return <div className="text-center text-gray-400 py-8">Loading map...</div>;

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
        <Map size={20} /> World Map
      </h3>

      <div className="text-sm text-gray-400">
        Current: <span className="text-white font-medium">{mapData.current_location || 'Unknown'}</span>
      </div>

      {travelResult && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-gray-800/50 border border-gray-700/50 rounded-lg p-3 text-sm space-y-1"
        >
          {travelResult.hazard && (
            <p className="text-orange-400">⚠️ Hazard: {travelResult.hazard.type} — {travelResult.hazard.damage} damage</p>
          )}
          {travelResult.encounter && (
            <p className="text-red-400">⚔️ Encountered: {travelResult.encounter.enemy_name} (HP: {travelResult.encounter.enemy_hp})</p>
          )}
          {travelResult.boss && (
            <p className="text-purple-400">💀 Boss: {travelResult.boss.name}</p>
          )}
          {!travelResult.hazard && !travelResult.encounter && !travelResult.boss && (
            <p className="text-green-400">✓ Safe travels</p>
          )}
        </motion.div>
      )}

      <div className="grid grid-cols-1 gap-2">
        {mapData.regions?.map((region) => {
          const explored = region.explored;
          return (
            <motion.div
              key={region.name}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              className={`border rounded-lg p-3 ${
                explored
                  ? 'bg-gray-800/40 border-gray-700/50'
                  : 'bg-gray-900/60 border-gray-800/30'
              } ${region.is_current ? 'ring-1 ring-amber-500/50' : ''}`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {explored ? <Eye size={14} className="text-green-400" /> : <EyeOff size={14} className="text-gray-600" />}
                  <span className={`font-medium text-sm ${explored ? 'text-white' : 'text-gray-500'}`}>
                    {explored ? region.name : '???'}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {region.has_boss && <Skull size={14} className="text-red-400" />}
                  {region.danger !== 'none' && (
                    <span className="text-xs">{hazardIcons[region.danger]}</span>
                  )}
                </div>
              </div>

              {explored && (
                <>
                  <p className="text-xs text-gray-400 mt-1">{region.description}</p>
                  <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                    <span>Lvl {region.level_range?.[0]}-{region.level_range?.[1]}</span>
                    <span>Encounter: {Math.round((region.encounter_rate || 0) * 100)}%</span>
                  </div>
                </>
              )}

              {region.connected && !region.is_current && (
                <button
                  onClick={() => handleTravel(region.key)}
                  disabled={travelling === region.key}
                  className="mt-2 w-full text-xs py-1.5 rounded bg-blue-600/30 hover:bg-blue-600/50 text-blue-300 transition disabled:opacity-50 flex items-center justify-center gap-1"
                >
                  <Navigation size={12} />
                  {travelling === region.key ? 'Travelling...' : 'Travel Here'}
                </button>
              )}
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
