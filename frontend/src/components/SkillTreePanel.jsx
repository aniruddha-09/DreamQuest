import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Zap, Lock, Unlock, Star, Swords, Shield, Sparkles } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

const tierColors = {
  1: 'from-green-500/20 to-green-600/20 border-green-500/40',
  2: 'from-blue-500/20 to-blue-600/20 border-blue-500/40',
  3: 'from-purple-500/20 to-purple-600/20 border-purple-500/40',
};

const tierLabels = { 1: 'Apprentice', 2: 'Journeyman', 3: 'Master' };

const typeIcons = {
  active: Swords,
  passive: Shield,
  ultimate: Sparkles,
};

export default function SkillTreePanel() {
  const { activeCharacter } = useStore();
  const [skills, setSkills] = useState(null);
  const [unlocking, setUnlocking] = useState(null);

  const load = async () => {
    if (!activeCharacter) return;
    try {
      const data = await api.getSkills(activeCharacter.id);
      setSkills(data);
    } catch (e) {
      toast.error(e.message);
    }
  };

  useEffect(() => { load(); }, [activeCharacter?.id]);

  const handleUnlock = async (key) => {
    setUnlocking(key);
    try {
      await api.unlockSkill(activeCharacter.id, key);
      toast.success('Skill unlocked!');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
    setUnlocking(null);
  };

  if (!skills) return <div className="text-center text-gray-400 py-8">Loading skills...</div>;

  const grouped = {};
  skills.skills.forEach((s) => {
    if (!grouped[s.tier]) grouped[s.tier] = [];
    grouped[s.tier].push(s);
  });

  return (
    <div className="space-y-6">
      <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
        <Zap size={20} /> Skill Tree — {skills.class}
      </h3>

      {[1, 2, 3].map((tier) => (
        <div key={tier}>
          <div className="text-sm font-semibold text-gray-300 mb-2 flex items-center gap-2">
            <Star size={14} className={tier === 3 ? 'text-purple-400' : tier === 2 ? 'text-blue-400' : 'text-green-400'} />
            Tier {tier} — {tierLabels[tier]}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AnimatePresence>
              {(grouped[tier] || []).map((skill) => {
                const Icon = typeIcons[skill.type] || Zap;
                return (
                  <motion.div
                    key={skill.key}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`relative border rounded-lg p-3 bg-gradient-to-br ${
                      skill.unlocked ? tierColors[tier] : 'from-gray-800/50 to-gray-900/50 border-gray-700/40'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-2">
                        <Icon size={16} className={skill.unlocked ? 'text-amber-400' : 'text-gray-500'} />
                        <span className={`font-medium text-sm ${skill.unlocked ? 'text-white' : 'text-gray-400'}`}>
                          {skill.name}
                        </span>
                      </div>
                      {skill.unlocked ? (
                        <Unlock size={14} className="text-green-400" />
                      ) : (
                        <Lock size={14} className="text-gray-500" />
                      )}
                    </div>
                    <p className="text-xs text-gray-400 mt-1">{skill.description}</p>
                    <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                      <span>Lvl {skill.level_req}</span>
                      {skill.mp_cost > 0 && <span>MP: {skill.mp_cost}</span>}
                      {skill.damage && <span>DMG: {skill.damage}</span>}
                    </div>
                    {!skill.unlocked && (
                      <button
                        onClick={() => handleUnlock(skill.key)}
                        disabled={unlocking === skill.key}
                        className="mt-2 w-full text-xs py-1 rounded bg-amber-600/30 hover:bg-amber-600/50 text-amber-300 transition disabled:opacity-50"
                      >
                        {unlocking === skill.key ? 'Unlocking...' : 'Unlock'}
                      </button>
                    )}
                  </motion.div>
                );
              })}
            </AnimatePresence>
          </div>
        </div>
      ))}
    </div>
  );
}
