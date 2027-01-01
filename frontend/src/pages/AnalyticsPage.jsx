import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { BarChart3, Download, Upload, Trophy, Skull, Clock, Swords } from 'lucide-react';
import toast from 'react-hot-toast';
import * as api from '../api';

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exportData, setExportData] = useState(null);
  const [importJson, setImportJson] = useState('');

  useEffect(() => {
    api.getUserAnalytics()
      .then(setAnalytics)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleExport = async (charId) => {
    try {
      const data = await api.exportCharacter(charId);
      setExportData(data);
      toast.success('Character exported!');
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleImport = async () => {
    try {
      const parsed = JSON.parse(importJson);
      await api.importCharacter(parsed);
      toast.success('Character imported!');
      setImportJson('');
    } catch (e) {
      toast.error(e.message || 'Invalid JSON');
    }
  };

  if (loading) return <div className="text-center text-gray-400 py-12">Loading analytics...</div>;

  return (
    <div className="max-w-2xl mx-auto p-4 space-y-6">
      <h2 className="text-2xl font-bold text-amber-400 flex items-center gap-2">
        <BarChart3 size={24} /> Player Analytics
      </h2>

      {analytics && (
        <>
          {/* Stats Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { icon: Swords, label: 'Total Sessions', value: analytics.total_sessions, color: 'text-blue-400' },
              { icon: Trophy, label: 'Victories', value: analytics.victories, color: 'text-green-400' },
              { icon: Skull, label: 'Deaths', value: analytics.deaths, color: 'text-red-400' },
              { icon: Clock, label: 'Total Turns', value: analytics.total_turns, color: 'text-purple-400' },
            ].map(({ icon: Icon, label, value, color }) => (
              <motion.div
                key={label}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-gray-800/50 border border-gray-700/50 rounded-lg p-3 text-center"
              >
                <Icon size={18} className={`mx-auto mb-1 ${color}`} />
                <div className="text-xl font-bold text-white">{value ?? 0}</div>
                <div className="text-xs text-gray-500">{label}</div>
              </motion.div>
            ))}
          </div>

          {/* Win Rate */}
          {(analytics.victories > 0 || analytics.deaths > 0) && (
            <div className="bg-gray-800/50 border border-gray-700/50 rounded-lg p-4">
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-400">Win Rate</span>
                <span className="text-white font-medium">
                  {Math.round((analytics.victories / (analytics.victories + analytics.deaths)) * 100)}%
                </span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden flex">
                <div
                  className="h-full bg-green-500"
                  style={{ width: `${(analytics.victories / (analytics.victories + analytics.deaths)) * 100}%` }}
                />
                <div
                  className="h-full bg-red-500"
                  style={{ width: `${(analytics.deaths / (analytics.victories + analytics.deaths)) * 100}%` }}
                />
              </div>
            </div>
          )}

          {/* Top Characters */}
          {analytics.top_characters?.length > 0 && (
            <div>
              <h3 className="text-lg font-bold text-gray-300 mb-3">Characters</h3>
              <div className="space-y-2">
                {analytics.top_characters.map((char) => (
                  <div key={char.id} className="flex items-center justify-between border border-gray-700/50 rounded-lg p-3 bg-gray-800/30">
                    <div>
                      <span className="text-white font-medium">{char.name}</span>
                      <span className="text-xs text-gray-500 ml-2">Lvl {char.level} {char.race} {char.char_class}</span>
                    </div>
                    <button
                      onClick={() => handleExport(char.id)}
                      className="text-xs px-3 py-1 rounded bg-blue-600/30 hover:bg-blue-600/50 text-blue-300 transition flex items-center gap-1"
                    >
                      <Download size={12} /> Export
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* Export Data Display */}
      {exportData && (
        <div className="bg-gray-800/50 border border-gray-700/50 rounded-lg p-4">
          <h3 className="text-sm font-bold text-gray-300 mb-2 flex items-center gap-2">
            <Download size={14} /> Export Data
          </h3>
          <textarea
            readOnly
            value={JSON.stringify(exportData, null, 2)}
            className="w-full h-32 bg-gray-900 border border-gray-700 rounded p-2 text-xs text-gray-300 font-mono"
          />
          <button
            onClick={() => {
              navigator.clipboard.writeText(JSON.stringify(exportData));
              toast.success('Copied!');
            }}
            className="mt-2 w-full py-1.5 rounded bg-gray-700 hover:bg-gray-600 text-gray-300 text-sm transition"
          >
            Copy to Clipboard
          </button>
        </div>
      )}

      {/* Import */}
      <div className="bg-gray-800/50 border border-gray-700/50 rounded-lg p-4">
        <h3 className="text-sm font-bold text-gray-300 mb-2 flex items-center gap-2">
          <Upload size={14} /> Import Character
        </h3>
        <textarea
          value={importJson}
          onChange={(e) => setImportJson(e.target.value)}
          placeholder="Paste exported character JSON here..."
          className="w-full h-24 bg-gray-900 border border-gray-700 rounded p-2 text-xs text-gray-300 font-mono"
        />
        <button
          onClick={handleImport}
          disabled={!importJson.trim()}
          className="mt-2 w-full py-1.5 rounded bg-green-600/30 hover:bg-green-600/50 text-green-300 text-sm transition disabled:opacity-50"
        >
          Import
        </button>
      </div>
    </div>
  );
}
