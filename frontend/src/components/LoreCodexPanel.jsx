import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { BookOpen, Lock, ChevronDown, ChevronRight } from 'lucide-react';
import toast from 'react-hot-toast';
import * as api from '../api';

const categoryIcons = {
  races: '🧝', world: '🌍', history: '📜', magic: '✨', factions: '⚔️',
};

export default function LoreCodexPanel() {
  const [lore, setLore] = useState([]);
  const [progress, setProgress] = useState(null);
  const [expanded, setExpanded] = useState(null);

  useEffect(() => {
    api.getLore().then(setLore).catch(() => {});
    api.getLoreProgress().then(setProgress).catch(() => {});
  }, []);

  const toggle = (key) => setExpanded(expanded === key ? null : key);

  const grouped = {};
  lore.forEach((entry) => {
    if (!grouped[entry.category]) grouped[entry.category] = [];
    grouped[entry.category].push(entry);
  });

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
        <BookOpen size={20} /> Lore Codex
      </h3>

      {progress && (
        <div className="text-sm text-gray-400">
          Discovered: {progress.unlocked}/{progress.total} entries
          <div className="mt-1 h-1.5 bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-amber-500 rounded-full transition-all"
              style={{ width: `${(progress.unlocked / progress.total) * 100}%` }}
            />
          </div>
        </div>
      )}

      {Object.entries(grouped).map(([category, entries]) => (
        <div key={category}>
          <div className="text-sm font-semibold text-gray-300 mb-2 flex items-center gap-2">
            <span>{categoryIcons[category] || '📖'}</span>
            <span className="capitalize">{category}</span>
            <span className="text-xs text-gray-500">({entries.length})</span>
          </div>
          <div className="space-y-2">
            {entries.map((entry) => (
              <motion.div
                key={entry.key}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className={`border rounded-lg overflow-hidden ${
                  entry.unlocked
                    ? 'border-gray-700/50 bg-gray-800/30'
                    : 'border-gray-800/30 bg-gray-900/40'
                }`}
              >
                <button
                  onClick={() => entry.unlocked && toggle(entry.key)}
                  className="w-full p-3 flex items-center justify-between text-left"
                  disabled={!entry.unlocked}
                >
                  <div className="flex items-center gap-2">
                    {entry.unlocked ? (
                      expanded === entry.key ? <ChevronDown size={14} /> : <ChevronRight size={14} />
                    ) : (
                      <Lock size={14} className="text-gray-600" />
                    )}
                    <span className={`text-sm ${entry.unlocked ? 'text-white' : 'text-gray-600'}`}>
                      {entry.unlocked ? entry.title : '???'}
                    </span>
                  </div>
                  {entry.unlocked && (
                    <span className="text-xs text-gray-500 capitalize">{entry.rarity}</span>
                  )}
                </button>
                {expanded === entry.key && entry.unlocked && (
                  <motion.div
                    initial={{ height: 0 }}
                    animate={{ height: 'auto' }}
                    className="px-3 pb-3"
                  >
                    <p className="text-xs text-gray-400 leading-relaxed">{entry.content}</p>
                  </motion.div>
                )}
                {!entry.unlocked && entry.hint && (
                  <div className="px-3 pb-2 text-xs text-gray-600 italic">{entry.hint}</div>
                )}
              </motion.div>
            ))}
          </div>
        </div>
      ))}

      {lore.length === 0 && (
        <p className="text-sm text-gray-500 text-center py-6">
          Explore the world to unlock lore entries!
        </p>
      )}
    </div>
  );
}
