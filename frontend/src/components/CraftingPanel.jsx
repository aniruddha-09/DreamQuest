import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Hammer, Package, Sparkles } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import * as api from '../api';

const rarityColors = {
  common: 'text-gray-300',
  uncommon: 'text-green-400',
  rare: 'text-blue-400',
  epic: 'text-purple-400',
  legendary: 'text-amber-400',
};

export default function CraftingPanel() {
  const { activeSession } = useStore();
  const [recipes, setRecipes] = useState([]);
  const [crafting, setCrafting] = useState(null);
  const [lastResult, setLastResult] = useState(null);

  useEffect(() => {
    api.getRecipes().then(setRecipes).catch(() => {});
  }, []);

  const handleCraft = async (key) => {
    if (!activeSession) return;
    setCrafting(key);
    try {
      const result = await api.craftItem(activeSession.id, key);
      setLastResult(result);
      toast.success(`Crafted ${result.item?.item_name || 'item'}!`);
    } catch (e) {
      toast.error(e.message);
    }
    setCrafting(null);
  };

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-bold text-amber-400 flex items-center gap-2">
        <Hammer size={20} /> Crafting Workshop
      </h3>

      {lastResult && (
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-green-900/30 border border-green-500/30 rounded-lg p-3"
        >
          <div className="flex items-center gap-2 text-green-400 text-sm font-medium">
            <Sparkles size={14} />
            Crafted: {lastResult.item?.item_name}
          </div>
          <p className="text-xs text-gray-400 mt-1">
            Quality: {lastResult.quality} • Rarity: {lastResult.item?.rarity}
          </p>
        </motion.div>
      )}

      <div className="grid grid-cols-1 gap-3">
        {recipes.map((recipe) => (
          <div
            key={recipe.key}
            className="border border-gray-700/50 rounded-lg p-3 bg-gray-800/30"
          >
            <div className="flex items-start justify-between">
              <div>
                <span className={`font-medium text-sm ${rarityColors[recipe.result_rarity] || 'text-white'}`}>
                  {recipe.name}
                </span>
                <span className="text-xs text-gray-500 ml-2">({recipe.result_type})</span>
              </div>
              <span className="text-xs text-gray-500">Lvl {recipe.level_req}</span>
            </div>
            <p className="text-xs text-gray-400 mt-1">{recipe.description}</p>
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              <Package size={12} className="text-gray-500" />
              {recipe.ingredients.map((ing, i) => (
                <span key={i} className="text-xs bg-gray-700/50 px-2 py-0.5 rounded text-gray-300">
                  {ing.name} ×{ing.quantity}
                </span>
              ))}
            </div>
            <button
              onClick={() => handleCraft(recipe.key)}
              disabled={crafting === recipe.key}
              className="mt-2 w-full text-xs py-1.5 rounded bg-amber-600/30 hover:bg-amber-600/50 text-amber-300 transition disabled:opacity-50"
            >
              {crafting === recipe.key ? 'Crafting...' : `Craft (${recipe.craft_time}s)`}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
