import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Skull, Swords, Heart, Shield, Zap } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

export default function BossPanel() {
  const { activeSession, bossState, setBossState } = useStore();
  const [attacking, setAttacking] = useState(false);
  const [lastResult, setLastResult] = useState(null);

  const load = async () => {
    if (!activeSession) return;
    try {
      const data = await api.getBossState(activeSession.id);
      setBossState(data);
    } catch (e) {
      toast.error(e.message);
    }
  };

  useEffect(() => { load(); }, [activeSession?.id]);

  const handleAttack = async () => {
    setAttacking(true);
    try {
      const result = await api.attackBoss(activeSession.id);
      setLastResult(result);
      if (result.boss_state) setBossState({ active: true, ...result.boss_state });
      if (result.victory) {
        toast.success(`🎉 Boss defeated! +${result.victory.xp}XP +${result.victory.gold}G`);
        setBossState({ active: false });
      }
    } catch (e) {
      toast.error(e.message);
    }
    setAttacking(false);
  };

  if (!bossState?.active) return null;

  const hpPercent = (bossState.hp / bossState.max_hp) * 100;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="border-2 border-red-500/40 rounded-xl p-4 bg-gradient-to-br from-red-900/20 to-gray-900/40"
    >
      <div className="flex items-center gap-2 mb-3">
        <Skull size={20} className="text-red-400" />
        <h3 className="text-lg font-bold text-red-400">{bossState.name}</h3>
        <span className="text-xs bg-red-900/30 px-2 py-0.5 rounded text-red-300">
          Phase {bossState.phase}/{bossState.total_phases}
        </span>
      </div>

      {/* Boss HP Bar */}
      <div className="mb-3">
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span className="flex items-center gap-1"><Heart size={10} /> HP</span>
          <span>{bossState.hp}/{bossState.max_hp}</span>
        </div>
        <div className="h-3 bg-gray-700 rounded-full overflow-hidden">
          <motion.div
            className={`h-full rounded-full ${
              hpPercent > 50 ? 'bg-red-500' : hpPercent > 25 ? 'bg-orange-500' : 'bg-red-700'
            }`}
            animate={{ width: `${hpPercent}%` }}
            transition={{ duration: 0.5 }}
          />
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 text-xs text-gray-400 mb-3">
        <div className="flex items-center gap-1"><Shield size={10} /> Armor: {bossState.armor}</div>
        <div className="flex items-center gap-1"><Swords size={10} /> ATK: {bossState.damage}</div>
        <div className="flex items-center gap-1"><Zap size={10} /> Abilities: {bossState.abilities?.length || 0}</div>
      </div>

      {/* Last attack result */}
      {lastResult && (
        <div className="text-xs bg-gray-800/50 rounded p-2 mb-3 space-y-1">
          {lastResult.player_attack && (
            <p className="text-green-400">
              You dealt {lastResult.player_attack.damage} damage
              {lastResult.player_attack.roll?.is_critical ? ' (CRITICAL!)' : ''}
            </p>
          )}
          {lastResult.boss_turn?.events?.map((evt, i) => (
            <p key={i} className="text-red-400">
              {evt.ability || 'Attack'}: {evt.damage > 0 ? `${evt.damage} damage` : evt.effect || 'No effect'}
            </p>
          ))}
        </div>
      )}

      <button
        onClick={handleAttack}
        disabled={attacking}
        className="w-full py-2 rounded-lg bg-red-600/40 hover:bg-red-600/60 text-red-200 font-medium transition disabled:opacity-50 flex items-center justify-center gap-2"
      >
        <Swords size={16} />
        {attacking ? 'Attacking...' : 'Attack Boss'}
      </button>
    </motion.div>
  );
}
