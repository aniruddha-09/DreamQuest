import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { ScrollText, Plus, CheckCircle, XCircle, Target } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

const statusColors = {
  active: 'text-yellow-400',
  completed: 'text-green-400',
  failed: 'text-red-400',
  abandoned: 'text-gray-500',
};

export default function QuestLogPanel() {
  const { activeSession, quests, setQuests } = useStore();
  const [generating, setGenerating] = useState(false);

  const load = async () => {
    if (!activeSession) return;
    try {
      const data = await api.getQuests(activeSession.id);
      setQuests(data);
    } catch (e) {
      toast.error(e.message);
    }
  };

  useEffect(() => { load(); }, [activeSession?.id]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await api.generateQuest(activeSession.id);
      toast.success('New quest available!');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
    setGenerating(false);
  };

  const handleProgress = async (id) => {
    try {
      await api.progressQuest(id);
      toast.success('Quest progress updated!');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleComplete = async (id) => {
    try {
      const rewards = await api.completeQuest(id);
      toast.success(`Quest complete! +${rewards.xp}XP +${rewards.gold}G`);
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleAbandon = async (id) => {
    try {
      await api.abandonQuest(id);
      toast('Quest abandoned');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
          <ScrollText size={20} /> Quest Log
        </h3>
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="text-xs px-3 py-1.5 rounded bg-amber-600/30 hover:bg-amber-600/50 text-amber-300 transition disabled:opacity-50 flex items-center gap-1"
        >
          <Plus size={12} />
          {generating ? 'Finding...' : 'Find Quest'}
        </button>
      </div>

      {quests.length === 0 && (
        <p className="text-sm text-gray-500 text-center py-6">No active quests. Find one to begin!</p>
      )}

      <div className="space-y-3">
        {quests.map((quest) => (
          <motion.div
            key={quest.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="border border-gray-700/50 rounded-lg p-3 bg-gray-800/30"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Target size={14} className={statusColors[quest.status]} />
                <span className="font-medium text-sm text-white">{quest.title}</span>
              </div>
              <span className={`text-xs capitalize ${statusColors[quest.status]}`}>{quest.status}</span>
            </div>
            <p className="text-xs text-gray-400 mt-1">{quest.description}</p>

            <div className="mt-2 flex items-center gap-3 text-xs text-gray-500">
              <span>Type: {quest.quest_type}</span>
              <span>Progress: {quest.current_progress}/{quest.required_progress}</span>
            </div>

            {/* Progress bar */}
            <div className="mt-2 h-1.5 bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-amber-500 rounded-full transition-all"
                style={{ width: `${Math.min(100, (quest.current_progress / quest.required_progress) * 100)}%` }}
              />
            </div>

            <div className="mt-2 flex items-center gap-3 text-xs text-gray-500">
              <span>Rewards: {quest.xp_reward}XP, {quest.gold_reward}G</span>
            </div>

            {quest.status === 'active' && (
              <div className="mt-2 flex gap-2">
                <button
                  onClick={() => handleProgress(quest.id)}
                  className="flex-1 text-xs py-1 rounded bg-blue-600/30 hover:bg-blue-600/50 text-blue-300 transition flex items-center justify-center gap-1"
                >
                  <Target size={12} /> Progress
                </button>
                <button
                  onClick={() => handleComplete(quest.id)}
                  className="flex-1 text-xs py-1 rounded bg-green-600/30 hover:bg-green-600/50 text-green-300 transition flex items-center justify-center gap-1"
                >
                  <CheckCircle size={12} /> Complete
                </button>
                <button
                  onClick={() => handleAbandon(quest.id)}
                  className="text-xs py-1 px-2 rounded bg-red-600/20 hover:bg-red-600/30 text-red-400 transition"
                >
                  <XCircle size={12} />
                </button>
              </div>
            )}
          </motion.div>
        ))}
      </div>
    </div>
  );
}
