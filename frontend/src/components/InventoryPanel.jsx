import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Package } from 'lucide-react';

const RARITY_COLORS = {
  common: 'text-gray-300 border-gray-600',
  uncommon: 'text-green-400 border-green-700',
  rare: 'text-blue-400 border-blue-700',
  epic: 'text-purple-400 border-purple-700',
  legendary: 'text-gold border-yellow-600',
};

const TYPE_ICONS = {
  weapon: '⚔️', armor: '🛡️', potion: '🧪', scroll: '📜',
  accessory: '💍', food: '🍖', key: '🔑', misc: '📦',
};

export default function InventoryPanel({ items, onUse }) {
  if (!items?.length) {
    return (
      <div className="card-dark text-center text-gray-500 py-8">
        <Package size={32} className="mx-auto mb-2 opacity-50" />
        <p className="text-sm">Inventory empty</p>
      </div>
    );
  }

  return (
    <div className="space-y-1">
      <AnimatePresence>
        {items.map((item) => (
          <motion.div
            key={item.id}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 20 }}
            className={`flex items-center gap-2 p-2 rounded-lg bg-gray-900/50 border ${RARITY_COLORS[item.rarity] || RARITY_COLORS.common} cursor-pointer hover:bg-gray-800/50 transition`}
            onClick={() => onUse?.(item.id)}
          >
            <span className="text-lg">{TYPE_ICONS[item.item_type] || '📦'}</span>
            <div className="flex-1 min-w-0">
              <div className="text-sm font-bold truncate">{item.item_name}</div>
              <div className="text-[10px] text-gray-500 truncate">{item.description}</div>
            </div>
            <div className="text-right">
              {item.quantity > 1 && <div className="text-xs text-gray-400">x{item.quantity}</div>}
              {item.equipped && <div className="text-[10px] text-green-400">EQUIPPED</div>}
              <div className="text-[10px] text-gray-600">{item.rarity}</div>
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
