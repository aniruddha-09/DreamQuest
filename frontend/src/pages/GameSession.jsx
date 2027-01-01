import React, { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Send, Backpack, Map, ArrowLeft, Loader2, Zap, Hammer, ScrollText, BookOpen, Cloud } from 'lucide-react';
import toast from 'react-hot-toast';
import useStore from '../store';
import {
  getSession, playerAction, combatAction, getInventory,
  useItem as apiUseItem, getNarrativeHistory, streamAction, endSession,
} from '../api';
import CharacterCard from '../components/CharacterCard';
import NarrativeDisplay from '../components/NarrativeDisplay';
import CombatPanel from '../components/CombatPanel';
import InventoryPanel from '../components/InventoryPanel';
import SkillTreePanel from '../components/SkillTreePanel';
import CraftingPanel from '../components/CraftingPanel';
import WorldMapPanel from '../components/WorldMapPanel';
import QuestLogPanel from '../components/QuestLogPanel';
import WeatherPanel from '../components/WeatherPanel';
import LoreCodexPanel from '../components/LoreCodexPanel';
import BossPanel from '../components/BossPanel';

export default function GameSession() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [input, setInput] = useState('');
  const [sidePanel, setSidePanel] = useState(null);
  const inputRef = useRef(null);

  const togglePanel = (name) => setSidePanel(sidePanel === name ? null : name);

  const {
    activeSession, setActiveSession,
    activeCharacter, setActiveCharacter,
    narrative, addNarrative, setNarrative,
    streamingText, setStreamingText, appendStreamingText,
    isStreaming, setIsStreaming,
    choices, setChoices,
    inCombat, combatState, setCombatState, setInCombat,
    inventory, setInventory,
    loading, setLoading,
  } = useStore();

  useEffect(() => {
    loadSession();
  }, [sessionId]);

  const loadSession = async () => {
    try {
      const data = await getSession(sessionId);
      setActiveSession(data.session);
      setActiveCharacter(data.character);
      setInventory(data.inventory || []);
      if (data.in_combat) {
        setCombatState(data.combat_state);
      }
      const history = await getNarrativeHistory(sessionId);
      setNarrative(history.map((e) => ({
        speaker: e.speaker,
        content: e.content,
        entry_type: e.entry_type,
        roll_result: e.roll_result,
        choices: e.choices,
      })));
      if (history.length > 0) {
        const last = history[history.length - 1];
        if (last.choices?.length) setChoices(last.choices);
      }
    } catch (err) {
      toast.error('Failed to load session');
      navigate('/');
    }
  };

  const handleAction = async (actionText) => {
    if (!actionText?.trim() || loading || isStreaming) return;
    setInput('');
    setLoading(true);
    setChoices([]);

    try {
      addNarrative({ speaker: 'player', content: actionText, entry_type: 'action' });

      // Try streaming first
      setIsStreaming(true);
      setStreamingText('');
      let fullText = '';
      let parsed = null;

      try {
        for await (const event of streamAction(sessionId, actionText)) {
          if (event.type === 'token') {
            fullText += event.content;
            appendStreamingText(event.content);
          } else if (event.type === 'parsed') {
            parsed = event.data;
          }
        }
      } catch {
        // Fallback to non-streaming
        setStreamingText('');
        const result = await playerAction(sessionId, actionText);
        fullText = result.narrative;
        parsed = { choices: result.choices, rewards: result.rewards, items: result.items, combat: result.combat };
        if (result.character) setActiveCharacter(result.character);
      }

      setIsStreaming(false);
      setStreamingText('');

      addNarrative({ speaker: 'dm', content: fullText, entry_type: 'narrative' });

      if (parsed?.choices?.length) setChoices(parsed.choices);
      if (parsed?.rewards) {
        if (parsed.rewards.xp) toast.success(`+${parsed.rewards.xp} XP`);
        if (parsed.rewards.gold) toast.success(`+${parsed.rewards.gold} gold`);
      }
      if (parsed?.items?.length) {
        parsed.items.forEach((i) => toast.success(`Found: ${i.name}`));
      }
      if (parsed?.combat) {
        setCombatState({
          enemy_name: parsed.combat.enemy,
          enemy_hp: parsed.combat.enemy_hp,
          round: 0,
          enemy: parsed.combat,
        });
        toast('⚔️ Combat begins!', { icon: '🐉' });
      }

      // Refresh character
      const updated = await getSession(sessionId);
      setActiveCharacter(updated.character);
      setInventory(updated.inventory || []);
    } catch (err) {
      toast.error(err.message);
      setIsStreaming(false);
      setStreamingText('');
    } finally {
      setLoading(false);
    }
  };

  const handleCombat = async (action, spellName = null, itemId = null) => {
    setLoading(true);
    try {
      const result = await combatAction(sessionId, action, spellName, itemId);

      if (result.player_action?.description) {
        addNarrative({ speaker: 'dm', content: result.player_action.description, entry_type: 'combat' });
      }
      if (result.enemy_action?.description) {
        addNarrative({ speaker: 'dm', content: result.enemy_action.description, entry_type: 'combat' });
      }

      if (result.combat_over) {
        setInCombat(false);
        setCombatState(null);
        if (result.outcome?.victory) {
          toast.success(`Victory! +${result.outcome.xp_gained} XP, +${result.outcome.gold_gained} gold`);
          if (result.outcome.leveled_up) toast.success(`Level Up! Now level ${result.outcome.new_level}!`);
          if (result.narrative) {
            addNarrative({ speaker: 'dm', content: result.narrative.narrative, entry_type: 'narrative' });
            if (result.narrative.choices?.length) setChoices(result.narrative.choices);
          }
        } else if (result.outcome?.victory === false) {
          toast.error(`${activeCharacter?.name} has fallen...`);
          addNarrative({ speaker: 'dm', content: `${activeCharacter?.name} has been slain by ${result.outcome.enemy}. Final score: ${result.outcome.final_score}`, entry_type: 'death' });
        }
      } else if (result.combat_state) {
        setCombatState(result.combat_state);
      }

      const updated = await getSession(sessionId);
      setActiveCharacter(updated.character);
      setInventory(updated.inventory || []);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleUseItem = async (itemId) => {
    try {
      const result = await apiUseItem(sessionId, itemId);
      toast.success(`${result.item}: ${result.effect}${result.healed ? ` (+${result.healed} HP)` : ''}`);
      const updated = await getSession(sessionId);
      setActiveCharacter(updated.character);
      setInventory(updated.inventory || []);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleEnd = async () => {
    try {
      await endSession(sessionId);
      toast.success('Adventure ended');
      navigate('/');
    } catch (err) {
      toast.error(err.message);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
      {/* Sidebar */}
      <div className="lg:col-span-1 space-y-3">
        <button onClick={() => navigate('/')} className="text-gray-500 hover:text-gold text-sm flex items-center gap-1 transition">
          <ArrowLeft size={14} /> Back
        </button>

        {activeCharacter && <CharacterCard character={activeCharacter} compact />}

        {activeSession && (
          <div className="card-dark text-sm space-y-1">
            <div className="text-gold font-bold">{activeSession.title}</div>
            <div className="text-gray-500 text-xs">{activeSession.genre} · {activeSession.difficulty}</div>
            <div className="text-gray-500 text-xs">📍 {activeSession.current_location}</div>
            <div className="text-gray-500 text-xs">Turn {activeSession.turn_count}</div>
          </div>
        )}

        <div className="grid grid-cols-3 gap-1.5">
          {[
            { key: 'inventory', icon: Backpack, label: 'Pack' },
            { key: 'skills', icon: Zap, label: 'Skills' },
            { key: 'crafting', icon: Hammer, label: 'Craft' },
            { key: 'map', icon: Map, label: 'Map' },
            { key: 'quests', icon: ScrollText, label: 'Quests' },
            { key: 'weather', icon: Cloud, label: 'World' },
            { key: 'lore', icon: BookOpen, label: 'Lore' },
          ].map(({ key, icon: Icon, label }) => (
            <button
              key={key}
              onClick={() => togglePanel(key)}
              className={`btn-secondary text-xs flex items-center justify-center gap-1 py-1.5 ${sidePanel === key ? 'bg-gold/20 text-gold border-gold/30' : ''}`}
            >
              <Icon size={12} /> {label}
            </button>
          ))}
          <button onClick={handleEnd} className="btn-danger text-xs col-span-2">End Adventure</button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto scrollbar-thin">
          {sidePanel === 'inventory' && <InventoryPanel items={inventory} onUse={handleUseItem} />}
          {sidePanel === 'skills' && <SkillTreePanel />}
          {sidePanel === 'crafting' && <CraftingPanel />}
          {sidePanel === 'map' && <WorldMapPanel />}
          {sidePanel === 'quests' && <QuestLogPanel />}
          {sidePanel === 'weather' && <WeatherPanel />}
          {sidePanel === 'lore' && <LoreCodexPanel />}
        </div>
      </div>

      {/* Main game area */}
      <div className="lg:col-span-3 flex flex-col">
        <NarrativeDisplay narrative={narrative} streamingText={streamingText} isStreaming={isStreaming} />

        {/* Boss panel */}
        <BossPanel />

        {/* Combat panel */}
        {inCombat && combatState && (
          <div className="mt-4">
            <CombatPanel
              combatState={combatState}
              character={activeCharacter}
              inventory={inventory}
              onAction={handleCombat}
              loading={loading}
            />
          </div>
        )}

        {/* Choices */}
        {!inCombat && choices.length > 0 && !isStreaming && (
          <div className="mt-4 space-y-2">
            <div className="text-xs text-gray-500 uppercase tracking-wider">Choose your path:</div>
            {choices.map((choice, i) => (
              <motion.button
                key={i}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.1 }}
                onClick={() => handleAction(choice)}
                disabled={loading}
                className="w-full text-left p-3 rounded-lg bg-gray-800/60 border border-gray-700 hover:border-gold/50 hover:bg-gray-800 transition text-sm text-gray-300"
              >
                <span className="text-gold mr-2">{i + 1}.</span> {choice}
              </motion.button>
            ))}
          </div>
        )}

        {/* Input */}
        {!inCombat && activeCharacter?.alive && (
          <form onSubmit={(e) => { e.preventDefault(); handleAction(input); }} className="mt-4 flex gap-2">
            <input
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              className="input-field flex-1"
              placeholder="What do you do?"
              disabled={loading || isStreaming}
            />
            <button type="submit" disabled={loading || isStreaming || !input.trim()} className="btn-primary flex items-center gap-1">
              {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
            </button>
          </form>
        )}

        {activeCharacter && !activeCharacter.alive && (
          <div className="mt-4 text-center py-8 card-dark border-blood/50">
            <span className="text-5xl">💀</span>
            <h3 className="font-quest text-xl text-blood mt-2">Your character has fallen</h3>
            <p className="text-gray-500 text-sm mt-1">Their story ends here, but their legend lives on.</p>
            <button onClick={() => navigate('/')} className="btn-primary mt-4">Return to Dashboard</button>
          </div>
        )}
      </div>
    </div>
  );
}
