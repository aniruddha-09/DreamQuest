import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Sword, Shield, Sparkles, DoorOpen, Package } from 'lucide-react';
import StatBar from './StatBar';

export default function CombatPanel({ combatState, character, inventory, onAction, loading }) {
  const [selectedSpell, setSelectedSpell] = useState('');

  if (!combatState) return null;

  const { enemy_name, enemy_hp, player_hp, round } = combatState;
  const enemyMaxHp = combatState.enemy?.hp_max || enemy_hp;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="card-dark border-blood/50"
    >
      <div className="text-center mb-3">
        <span className="text-blood font-bold text-lg">⚔️ COMBAT — Round {round || 1}</span>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <div className="text-xs text-gray-500 mb-1">Enemy</div>
          <div className="text-gold font-bold">{enemy_name}</div>
          <StatBar label="HP" current={enemy_hp} max={enemyMaxHp} color="bg-red-600" />
        </div>
        <div>
          <div className="text-xs text-gray-500 mb-1">You</div>
          <div className="text-gold font-bold">{character?.name}</div>
          <StatBar label="HP" current={character?.hp} max={character?.max_hp} color="bg-green-500" />
          <StatBar label="MP" current={character?.mp} max={character?.max_mp} color="bg-blue-500" />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={() => onAction('attack')}
          disabled={loading}
          className="btn-primary flex items-center justify-center gap-2"
        >
          <Sword size={16} /> Attack
        </button>
        <button
          onClick={() => onAction('defend')}
          disabled={loading}
          className="btn-secondary flex items-center justify-center gap-2"
        >
          <Shield size={16} /> Defend
        </button>
        <button
          onClick={() => onAction('spell', selectedSpell || 'Magic Missile')}
          disabled={loading || (character?.mp || 0) < 3}
          className="btn-secondary flex items-center justify-center gap-2 bg-mystic/20 hover:bg-mystic/30 border border-mystic/30"
        >
          <Sparkles size={16} /> Cast Spell
        </button>
        <button
          onClick={() => onAction('flee')}
          disabled={loading}
          className="btn-secondary flex items-center justify-center gap-2 text-yellow-500"
        >
          <DoorOpen size={16} /> Flee
        </button>
      </div>

      {inventory?.some((i) => i.item_type === 'potion') && (
        <div className="mt-2">
          <button
            onClick={() => {
              const potion = inventory.find((i) => i.item_type === 'potion');
              if (potion) onAction('use_item', null, potion.id);
            }}
            disabled={loading}
            className="w-full btn-secondary flex items-center justify-center gap-2 text-green-400"
          >
            <Package size={16} /> Use Potion
          </button>
        </div>
      )}
    </motion.div>
  );
}
