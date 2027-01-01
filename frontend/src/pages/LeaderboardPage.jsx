import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Trophy, Crown, Skull } from 'lucide-react';
import { getLeaderboard } from '../api';

export default function LeaderboardPage() {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getLeaderboard(50)
      .then(setEntries)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const medals = ['🥇', '🥈', '🥉'];

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="font-quest text-2xl text-gold mb-6 text-center flex items-center justify-center gap-2">
        <Trophy size={24} /> Hall of Legends
      </h1>

      {loading ? (
        <div className="text-center text-gray-500 py-12">Loading...</div>
      ) : entries.length === 0 ? (
        <div className="card text-center py-12 text-gray-500">
          <Crown size={48} className="mx-auto mb-3 opacity-30" />
          <p>No legends yet. Be the first to etch your name in history!</p>
        </div>
      ) : (
        <div className="space-y-2">
          {entries.map((entry, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className={`card flex items-center gap-3 ${i < 3 ? 'border-gold/30' : ''}`}
            >
              <div className="text-2xl w-10 text-center">
                {i < 3 ? medals[i] : <span className="text-sm text-gray-600">#{i + 1}</span>}
              </div>
              <div className="flex-1">
                <div className="font-bold text-gold">{entry.character_name}</div>
                <div className="text-xs text-gray-500">
                  by {entry.username} · Lv.{entry.level} · {entry.kills} kills · {entry.quests_completed} quests
                </div>
              </div>
              <div className="text-right">
                <div className="font-bold text-lg text-gold">{entry.score.toLocaleString()}</div>
                <div className="text-[10px] text-gray-600 flex items-center gap-1 justify-end">
                  <Skull size={10} /> {entry.cause_of_death || 'Unknown'}
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
