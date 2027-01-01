import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';
import useStore from '../store';
import { createCharacter } from '../api';

const RACE_INFO = {
  Human: { icon: '👤', desc: 'Versatile and adaptable. Balanced stat bonuses.' },
  Elf: { icon: '🧝', desc: 'Graceful and wise. Bonus to DEX and INT.' },
  Dwarf: { icon: '⛏️', desc: 'Tough and sturdy. Bonus to STR and CON.' },
  Halfling: { icon: '🍀', desc: 'Lucky and nimble. Bonus to DEX and CHA.' },
  Orc: { icon: '👹', desc: 'Raw power. Massive STR and CON bonus.' },
  Dragonborn: { icon: '🐲', desc: 'Majestic and fierce. Bonus to STR and CHA.' },
  Tiefling: { icon: '😈', desc: 'Cunning and charming. Bonus to INT and CHA.' },
  Gnome: { icon: '🔧', desc: 'Brilliant tinkerers. Major INT bonus.' },
};

const CLASS_INFO = {
  Adventurer: { icon: '🗡️', desc: 'Jack of all trades. Balanced starting abilities.' },
  Warrior: { icon: '⚔️', desc: 'Tank with heavy armor. High HP, low MP.' },
  Mage: { icon: '🔮', desc: 'Master of arcane magic. Low HP, massive MP.' },
  Rogue: { icon: '🗝️', desc: 'Stealth and precision. DEX-based combat.' },
  Cleric: { icon: '✝️', desc: 'Healer and smiter. Balanced HP and MP.' },
  Ranger: { icon: '🏹', desc: 'Ranged combat expert. DEX-based with nature skills.' },
  Bard: { icon: '🎵', desc: 'Charm and inspire. CHA-based support.' },
  Necromancer: { icon: '💀', desc: 'Dark magic master. INT-based with summons.' },
};

export default function CharacterCreator() {
  const [name, setName] = useState('');
  const [race, setRace] = useState('Human');
  const [charClass, setCharClass] = useState('Adventurer');
  const [backstory, setBackstory] = useState('');
  const [personality, setPersonality] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { characters, setCharacters } = useStore();

  const handleCreate = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const char = await createCharacter({
        name,
        race,
        char_class: charClass,
        backstory,
        personality,
      });
      setCharacters([char, ...characters]);
      toast.success(`${name} the ${race} ${charClass} has been created!`);
      navigate('/');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="max-w-2xl mx-auto">
      <h1 className="font-quest text-2xl text-gold mb-6 text-center">⚒️ Forge Your Character</h1>

      <form onSubmit={handleCreate} className="space-y-6">
        <div className="card">
          <label className="text-xs text-gray-400 mb-1 block">Character Name</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="input-field text-lg font-quest"
            placeholder="Enter a name..."
            required
            maxLength={50}
          />
        </div>

        <div className="card">
          <label className="text-xs text-gray-400 mb-2 block">Race</label>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {Object.entries(RACE_INFO).map(([r, info]) => (
              <button
                type="button"
                key={r}
                onClick={() => setRace(r)}
                className={`p-3 rounded-lg border text-center transition ${
                  race === r ? 'border-gold bg-gold/10 text-gold' : 'border-gray-700 text-gray-400 hover:border-gray-500'
                }`}
              >
                <span className="text-2xl block">{info.icon}</span>
                <span className="text-sm font-bold block mt-1">{r}</span>
                <span className="text-[10px] text-gray-500 block mt-1">{info.desc}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="card">
          <label className="text-xs text-gray-400 mb-2 block">Class</label>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {Object.entries(CLASS_INFO).map(([c, info]) => (
              <button
                type="button"
                key={c}
                onClick={() => setCharClass(c)}
                className={`p-3 rounded-lg border text-center transition ${
                  charClass === c ? 'border-gold bg-gold/10 text-gold' : 'border-gray-700 text-gray-400 hover:border-gray-500'
                }`}
              >
                <span className="text-2xl block">{info.icon}</span>
                <span className="text-sm font-bold block mt-1">{c}</span>
                <span className="text-[10px] text-gray-500 block mt-1">{info.desc}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="card space-y-4">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Backstory (optional)</label>
            <textarea
              value={backstory}
              onChange={(e) => setBackstory(e.target.value)}
              className="input-field h-24"
              placeholder="What is your character's origin story?"
            />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Personality (optional)</label>
            <textarea
              value={personality}
              onChange={(e) => setPersonality(e.target.value)}
              className="input-field h-20"
              placeholder="How does your character behave?"
            />
          </div>
        </div>

        <button type="submit" disabled={loading || !name} className="btn-primary w-full py-3 text-lg">
          {loading ? 'Forging...' : '⚒️ Create Character'}
        </button>
      </form>
    </motion.div>
  );
}
