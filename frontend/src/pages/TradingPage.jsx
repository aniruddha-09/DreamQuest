import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { ArrowLeftRight, Check, X, Package } from 'lucide-react';
import toast from 'react-hot-toast';
import * as api from '../api';

export default function TradingPage() {
  const [trades, setTrades] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.getPendingTrades();
      setTrades(data || []);
    } catch (e) {
      toast.error(e.message);
    }
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const handleAccept = async (id) => {
    try {
      await api.acceptTrade(id);
      toast.success('Trade accepted!');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleDecline = async (id) => {
    try {
      await api.declineTrade(id);
      toast('Trade declined');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  const handleCancel = async (id) => {
    try {
      await api.cancelTrade(id);
      toast('Trade cancelled');
      await load();
    } catch (e) {
      toast.error(e.message);
    }
  };

  if (loading) return <div className="text-center text-gray-400 py-12">Loading trades...</div>;

  return (
    <div className="max-w-2xl mx-auto p-4 space-y-6">
      <h2 className="text-2xl font-bold text-amber-400 flex items-center gap-2">
        <ArrowLeftRight size={24} /> Trading Post
      </h2>

      {trades.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          <Package size={48} className="mx-auto mb-3 opacity-40" />
          <p>No pending trades</p>
          <p className="text-xs mt-1">Trade offers appear here when another player sends one</p>
        </div>
      )}

      <div className="space-y-3">
        {trades.map((trade) => (
          <motion.div
            key={trade.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="border border-gray-700/50 rounded-xl p-4 bg-gray-800/30"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm font-medium text-white">
                Trade #{trade.id}
              </span>
              <span className="text-xs bg-yellow-900/30 text-yellow-400 px-2 py-0.5 rounded capitalize">
                {trade.status}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-4 mb-3">
              <div className="bg-green-900/10 border border-green-800/30 rounded-lg p-2">
                <div className="text-xs text-green-400 mb-1">Offering</div>
                {trade.offered_gold > 0 && (
                  <div className="text-sm text-yellow-400">{trade.offered_gold} Gold</div>
                )}
                {(trade.offered_items || []).map((item, i) => (
                  <div key={i} className="text-xs text-gray-300">{item}</div>
                ))}
                {!trade.offered_gold && !(trade.offered_items?.length) && (
                  <div className="text-xs text-gray-500">Nothing</div>
                )}
              </div>
              <div className="bg-blue-900/10 border border-blue-800/30 rounded-lg p-2">
                <div className="text-xs text-blue-400 mb-1">Requesting</div>
                {trade.requested_gold > 0 && (
                  <div className="text-sm text-yellow-400">{trade.requested_gold} Gold</div>
                )}
                {(trade.requested_items || []).map((item, i) => (
                  <div key={i} className="text-xs text-gray-300">{item}</div>
                ))}
                {!trade.requested_gold && !(trade.requested_items?.length) && (
                  <div className="text-xs text-gray-500">Nothing</div>
                )}
              </div>
            </div>

            {trade.status === 'pending' && (
              <div className="flex gap-2">
                {trade.is_incoming ? (
                  <>
                    <button
                      onClick={() => handleAccept(trade.id)}
                      className="flex-1 py-1.5 rounded bg-green-600/30 hover:bg-green-600/50 text-green-300 text-sm transition flex items-center justify-center gap-1"
                    >
                      <Check size={14} /> Accept
                    </button>
                    <button
                      onClick={() => handleDecline(trade.id)}
                      className="flex-1 py-1.5 rounded bg-red-600/20 hover:bg-red-600/30 text-red-400 text-sm transition flex items-center justify-center gap-1"
                    >
                      <X size={14} /> Decline
                    </button>
                  </>
                ) : (
                  <button
                    onClick={() => handleCancel(trade.id)}
                    className="w-full py-1.5 rounded bg-gray-600/30 hover:bg-gray-600/50 text-gray-300 text-sm transition"
                  >
                    Cancel Offer
                  </button>
                )}
              </div>
            )}
          </motion.div>
        ))}
      </div>
    </div>
  );
}
