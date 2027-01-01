import React from 'react';
import { motion } from 'framer-motion';
import StatBar from './StatBar';
import { Skull, Shield, Swords } from 'lucide-react';

const CLASS_ICONS = {
  Adventurer: '🗡️', Warrior: '⚔️', Mage: '🔮', Rogue: '🗝️',
  Cleric: '✝️', Ranger: '🏹', Bard: '🎵', Necromancer: '💀',
};

const RACE_ICONS = {
  Human: '👤', Elf: '🧝', Dwarf: '⛏️', Halfling: '🍀',
  Orc: '👹', Dragonborn: '🐲', Tiefling: '😈', Gnome: '🔧',
};

export default function CharacterCard({ character, onClick, compact = false }) {
  if (!character) return null;

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      onClick={onClick}
      className={`card ${onClick ? 'cursor-pointer hover:border-gold/50' : ''} ${!character.alive ? 'opacity-60' : ''}`}
    >
      <div className="flex items-start justify-between mb-2">
        <div>
          <h3 className="font-quest text-lg text-gold font-bold flex items-center gap-2">
            {RACE_ICONS[character.race] || '👤'}
            {character.name}
            {!character.alive && <Skull size={16} className="text-red-500" />}
          </h3>
          <p className="text-sm text-gray-400">
            {CLASS_ICONS[character.char_class] || '🗡️'} Lv.{character.level} {character.race} {character.char_class}
          </p>
        </div>
        <span className="text-gold text-sm font-bold">{character.gold}g</span>
      </div>

      <div className="space-y-1">
        <StatBar label="HP" current={character.hp} max={character.max_hp} color="bg-red-500" icon="❤️" />
        <StatBar label="MP" current={character.mp} max={character.max_mp} color="bg-blue-500" icon="💧" />
      </div>

      {!compact && (
        <>
          <div className="grid grid-cols-3 gap-2 mt-3">
            {[
              { label: 'STR', val: character.strength, color: 'text-red-400' },
              { label: 'DEX', val: character.dexterity, color: 'text-green-400' },
              { label: 'INT', val: character.intelligence, color: 'text-blue-400' },
              { label: 'WIS', val: character.wisdom, color: 'text-purple-400' },
              { label: 'CON', val: character.constitution, color: 'text-yellow-400' },
              { label: 'CHA', val: character.charisma, color: 'text-pink-400' },
            ].map((s) => (
              <div key={s.label} className="text-center bg-gray-900/50 rounded py-1">
                <div className="text-[10px] text-gray-500">{s.label}</div>
                <div className={`text-sm font-bold ${s.color}`}>{s.val}</div>
              </div>
            ))}
          </div>
          <div className="flex gap-3 mt-2 text-xs text-gray-500">
            <span className="flex items-center gap-1"><Swords size={12} /> {character.kills} kills</span>
            <span className="flex items-center gap-1"><Shield size={12} /> {character.quests_completed} quests</span>
            <span>XP: {character.experience}</span>
          </div>
        </>
      )}
    </motion.div>
  );
}
