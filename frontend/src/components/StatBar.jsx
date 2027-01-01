import React from 'react';
import { motion } from 'framer-motion';

export default function StatBar({ label, current, max, color = 'bg-green-500', icon }) {
  const pct = Math.max(0, Math.min(100, (current / max) * 100));

  return (
    <div className="flex items-center gap-2">
      {icon && <span className="text-sm">{icon}</span>}
      <span className="text-xs text-gray-400 w-8">{label}</span>
      <div className="flex-1 h-3 bg-gray-800 rounded-full overflow-hidden border border-gray-700">
        <motion.div
          className={`h-full ${color} rounded-full`}
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.5 }}
        />
      </div>
      <span className="text-xs font-bold text-gray-300 w-16 text-right">
        {current}/{max}
      </span>
    </div>
  );
}
