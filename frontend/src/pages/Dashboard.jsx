import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Plus, Play, Trash2, Scroll } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import { listCharacters, listSessions, deleteCharacter, createSession, endSession } from '../api';
import CharacterCard from '../components/CharacterCard';

const GENRE_ICONS = {
  fantasy: '🏰', 'sci-fi': '🚀', horror: '👻', steampunk: '⚙️',
  'post-apocalyptic': '☢️', mythological: '⚡', pirate: '🏴‍☠️', western: '🤠',
};

export default function Dashboard() {
  const { characters, setCharacters, sessions, setSessions, gameConfig } = useStore();
  const [showNewSession, setShowNewSession] = useState(false);
  const [selectedChar, setSelectedChar] = useState(null);
  const [genre, setGenre] = useState('fantasy');
  const [difficulty, setDifficulty] = useState('normal');
  const [title, setTitle] = useState('');
  const [worldSetting, setWorldSetting] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    listCharacters().then(setCharacters).catch(() => {});
    listSessions().then(setSessions).catch(() => {});
  }, []);

  const handleDelete = async (id) => {
    try {
      await deleteCharacter(id);
      setCharacters(characters.filter((c) => c.id !== id));
      toast.success('Character deleted');
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleNewSession = async (e) => {
    e.preventDefault();
    if (!selectedChar) return toast.error('Select a character');
    setLoading(true);
    try {
      const res = await createSession({
        character_id: selectedChar,
        genre,
        difficulty,
        title: title || 'New Adventure',
        world_setting: worldSetting,
      });
      toast.success('Adventure begins!');
      navigate(`/play/${res.session.id}`);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEndSession = async (id) => {
    try {
      await endSession(id);
      setSessions(sessions.map((s) => (s.id === id ? { ...s, status: 'completed' } : s)));
      toast.success('Adventure ended');
    } catch (err) {
      toast.error(err.message);
    }
  };

  const activeSessions = sessions.filter((s) => s.status === 'active');
  const pastSessions = sessions.filter((s) => s.status !== 'active');
  const aliveChars = characters.filter((c) => c.alive);

  return (
    <div className="space-y-8">
      {/* Active Adventures */}
      {activeSessions.length > 0 && (
        <section>
          <h2 className="font-quest text-xl text-gold mb-3 flex items-center gap-2">
            <Play size={20} /> Active Adventures
          </h2>
          <div className="grid gap-3">
            {activeSessions.map((s) => (
              <motion.div
                key={s.id}
                whileHover={{ scale: 1.01 }}
                className="card flex items-center justify-between cursor-pointer hover:border-gold/50"
                onClick={() => navigate(`/play/${s.id}`)}
              >
                <div>
                  <div className="font-bold text-gold flex items-center gap-2">
                    {GENRE_ICONS[s.genre] || '🏰'} {s.title}
                  </div>
                  <div className="text-xs text-gray-500">
                    {s.genre} · {s.difficulty} · Turn {s.turn_count} · 📍 {s.current_location}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button className="btn-primary text-sm py-1" onClick={(e) => { e.stopPropagation(); navigate(`/play/${s.id}`); }}>
                    Continue
                  </button>
                  <button className="btn-danger text-sm py-1" onClick={(e) => { e.stopPropagation(); handleEndSession(s.id); }}>
                    End
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        </section>
      )}

      {/* Characters */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-quest text-xl text-gold flex items-center gap-2">
            <Scroll size={20} /> Characters
          </h2>
          <Link to="/create" className="btn-primary text-sm flex items-center gap-1">
            <Plus size={14} /> New Character
          </Link>
        </div>

        {characters.length === 0 ? (
          <div className="card text-center py-12 text-gray-500">
            <span className="text-5xl block mb-3">🗡️</span>
            <p>No characters yet. Create one to begin your quest!</p>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 gap-3">
            {characters.map((c) => (
              <div key={c.id} className="relative group">
                <CharacterCard character={c} />
                <button
                  onClick={() => handleDelete(c.id)}
                  className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition p-1"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* New Adventure */}
      <section>
        <button
          onClick={() => setShowNewSession(!showNewSession)}
          className="btn-primary w-full py-3 text-lg flex items-center justify-center gap-2"
          disabled={aliveChars.length === 0}
        >
          <Plus size={20} /> Start New Adventure
        </button>

        {showNewSession && (
          <motion.form
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            onSubmit={handleNewSession}
            className="card mt-3 space-y-4"
          >
            <div>
              <label className="text-xs text-gray-400 mb-2 block">Choose Character</label>
              <div className="grid md:grid-cols-2 gap-2">
                {aliveChars.map((c) => (
                  <div
                    key={c.id}
                    onClick={() => setSelectedChar(c.id)}
                    className={`p-2 rounded-lg border cursor-pointer transition ${
                      selectedChar === c.id ? 'border-gold bg-gold/10' : 'border-gray-700 hover:border-gray-500'
                    }`}
                  >
                    <CharacterCard character={c} compact />
                  </div>
                ))}
              </div>
            </div>

            <div>
              <label className="text-xs text-gray-400 mb-1 block">Title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} className="input-field" placeholder="Name your adventure..." />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Genre</label>
                <div className="grid grid-cols-2 gap-1">
                  {(gameConfig?.genres || ['fantasy']).map((g) => (
                    <button
                      type="button"
                      key={g}
                      onClick={() => setGenre(g)}
                      className={`text-sm py-1 px-2 rounded transition ${genre === g ? 'bg-gold text-ink font-bold' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}
                    >
                      {GENRE_ICONS[g] || '🏰'} {g}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="text-xs text-gray-400 mb-1 block">Difficulty</label>
                <div className="space-y-1">
                  {(gameConfig?.difficulties || ['normal']).map((d) => (
                    <button
                      type="button"
                      key={d}
                      onClick={() => setDifficulty(d)}
                      className={`w-full text-sm py-1 px-2 rounded transition ${difficulty === d ? 'bg-gold text-ink font-bold' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}`}
                    >
                      {d}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div>
              <label className="text-xs text-gray-400 mb-1 block">World Setting (optional)</label>
              <textarea
                value={worldSetting}
                onChange={(e) => setWorldSetting(e.target.value)}
                className="input-field h-20"
                placeholder="Describe any custom world details..."
              />
            </div>

            <button type="submit" disabled={loading || !selectedChar} className="btn-primary w-full py-3 text-lg">
              {loading ? 'Creating...' : '⚔️ Begin Adventure'}
            </button>
          </motion.form>
        )}
      </section>

      {/* Past Adventures */}
      {pastSessions.length > 0 && (
        <section>
          <h2 className="font-quest text-lg text-gray-500 mb-2">Past Adventures</h2>
          <div className="space-y-1">
            {pastSessions.slice(0, 10).map((s) => (
              <div key={s.id} className="flex items-center justify-between py-2 px-3 bg-gray-900/30 rounded text-sm text-gray-500">
                <span>{GENRE_ICONS[s.genre] || '🏰'} {s.title}</span>
                <span>{s.status} · {s.turn_count} turns</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
