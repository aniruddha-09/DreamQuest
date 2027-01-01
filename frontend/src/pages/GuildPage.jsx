import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Shield, Plus, Users, Coins, LogOut, Crown, Trash2 } from 'lucide-react';
import toast from 'react-hot-toast';
import * as api from '../api';

export default function GuildPage() {
  const [myGuild, setMyGuild] = useState(null);
  const [guilds, setGuilds] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [emblem, setEmblem] = useState('⚔️');
  const [contributeAmount, setContributeAmount] = useState(10);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [mine, all] = await Promise.all([api.getMyGuild(), api.listGuilds()]);
      setMyGuild(mine?.guild !== null ? mine : null);
      setGuilds(all || []);
    } catch (e) {
      toast.error(e.message);
    }
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const handleCreate = async () => {
    try {
      await api.createGuild(name, description, emblem);
      toast.success('Guild created!');
      setShowCreate(false);
      setName('');
      setDescription('');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleJoin = async (id) => {
    try {
      await api.joinGuild(id);
      toast.success('Joined guild!');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleLeave = async (id) => {
    try {
      await api.leaveGuild(id);
      toast('Left guild');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleContribute = async (id) => {
    try {
      await api.contributeGold(id, contributeAmount);
      toast.success(`Contributed ${contributeAmount} gold!`);
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleDisband = async (id) => {
    try {
      await api.disbandGuild(id);
      toast('Guild disbanded');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  if (loading) return <div className="text-center text-gray-400 py-12">Loading guilds...</div>;

  return (
    <div className="max-w-2xl mx-auto p-4 space-y-6">
      <h2 className="text-2xl font-bold text-amber-400 flex items-center gap-2">
        <Shield size={24} /> Guilds
      </h2>

      {/* My Guild */}
      {myGuild && myGuild.guild !== null && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="border-2 border-amber-500/30 rounded-xl p-4 bg-gradient-to-br from-amber-900/10 to-gray-900/40"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <span className="text-2xl">{myGuild.emblem || '⚔️'}</span>
              <div>
                <h3 className="font-bold text-white">{myGuild.name}</h3>
                <p className="text-xs text-gray-400">{myGuild.description}</p>
              </div>
            </div>
            <Crown size={16} className="text-amber-400" />
          </div>

          <div className="grid grid-cols-3 gap-3 text-sm mb-3">
            <div className="text-center">
              <Users size={14} className="mx-auto text-gray-400 mb-1" />
              <div className="text-white font-medium">{myGuild.member_count || 0}</div>
              <div className="text-xs text-gray-500">Members</div>
            </div>
            <div className="text-center">
              <Coins size={14} className="mx-auto text-yellow-400 mb-1" />
              <div className="text-white font-medium">{myGuild.gold_bank || 0}</div>
              <div className="text-xs text-gray-500">Gold Bank</div>
            </div>
            <div className="text-center">
              <Shield size={14} className="mx-auto text-blue-400 mb-1" />
              <div className="text-white font-medium">Lvl {myGuild.level || 1}</div>
              <div className="text-xs text-gray-500">Guild Level</div>
            </div>
          </div>

          <div className="flex gap-2">
            <input
              type="number"
              value={contributeAmount}
              onChange={(e) => setContributeAmount(parseInt(e.target.value) || 0)}
              className="w-20 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-sm text-white"
              min="1"
            />
            <button
              onClick={() => handleContribute(myGuild.id)}
              className="flex-1 text-sm py-1 rounded bg-yellow-600/30 hover:bg-yellow-600/50 text-yellow-300 transition flex items-center justify-center gap-1"
            >
              <Coins size={14} /> Contribute Gold
            </button>
            <button
              onClick={() => handleLeave(myGuild.id)}
              className="text-sm py-1 px-3 rounded bg-red-600/20 hover:bg-red-600/30 text-red-400 transition"
            >
              <LogOut size={14} />
            </button>
          </div>
        </motion.div>
      )}

      {/* Create Guild */}
      {(!myGuild || myGuild.guild === null) && (
        <>
          {showCreate ? (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="border border-gray-700 rounded-xl p-4 bg-gray-800/50 space-y-3"
            >
              <h3 className="font-bold text-white">Create Guild</h3>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Guild name"
                className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-white text-sm"
              />
              <input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Description"
                className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-white text-sm"
              />
              <div className="flex gap-2">
                <button onClick={handleCreate} className="flex-1 py-2 rounded bg-amber-600 hover:bg-amber-700 text-white text-sm transition">
                  Create
                </button>
                <button onClick={() => setShowCreate(false)} className="py-2 px-4 rounded bg-gray-700 text-gray-300 text-sm">
                  Cancel
                </button>
              </div>
            </motion.div>
          ) : (
            <button
              onClick={() => setShowCreate(true)}
              className="w-full py-3 rounded-xl border-2 border-dashed border-gray-700 hover:border-amber-500/40 text-gray-400 hover:text-amber-400 transition flex items-center justify-center gap-2"
            >
              <Plus size={18} /> Create a Guild
            </button>
          )}
        </>
      )}

      {/* Guild List */}
      <div>
        <h3 className="text-lg font-bold text-gray-300 mb-3">All Guilds</h3>
        {guilds.length === 0 && (
          <p className="text-gray-500 text-sm text-center py-6">No guilds yet. Be the first to create one!</p>
        )}
        <div className="space-y-2">
          {guilds.map((guild) => (
            <div key={guild.id} className="border border-gray-700/50 rounded-lg p-3 bg-gray-800/30 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-lg">{guild.emblem || '⚔️'}</span>
                <div>
                  <span className="text-sm font-medium text-white">{guild.name}</span>
                  <div className="text-xs text-gray-500">
                    {guild.member_count} members • {guild.gold_bank}G
                  </div>
                </div>
              </div>
              {(!myGuild || myGuild.guild === null) && (
                <button
                  onClick={() => handleJoin(guild.id)}
                  className="text-xs px-3 py-1 rounded bg-blue-600/30 hover:bg-blue-600/50 text-blue-300 transition"
                >
                  Join
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
