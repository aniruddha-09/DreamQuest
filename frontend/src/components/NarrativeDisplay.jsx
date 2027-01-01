import React, { useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';

export default function NarrativeDisplay({ narrative, streamingText, isStreaming }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [narrative, streamingText]);

  return (
    <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-2 scroll-smooth">
      <AnimatePresence>
        {narrative.map((entry, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className={`${
              entry.speaker === 'player'
                ? 'ml-8 bg-gold/10 border-l-2 border-gold'
                : 'bg-gray-800/60 border-l-2 border-mystic'
            } p-3 rounded-r-lg`}
          >
            <div className="text-[10px] uppercase tracking-wider mb-1 text-gray-500">
              {entry.speaker === 'player' ? '⚔️ Your Action' : '🐉 Dungeon Master'}
            </div>
            <div className="narrative-text text-sm">
              <ReactMarkdown>{entry.content}</ReactMarkdown>
            </div>
            {entry.roll_result && (
              <div className="mt-1 text-xs text-yellow-400 font-mono">🎲 {entry.roll_result}</div>
            )}
          </motion.div>
        ))}
      </AnimatePresence>

      {isStreaming && streamingText && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-gray-800/60 border-l-2 border-mystic p-3 rounded-r-lg"
        >
          <div className="text-[10px] uppercase tracking-wider mb-1 text-gray-500">
            🐉 Dungeon Master
          </div>
          <div className="narrative-text text-sm">
            <ReactMarkdown>{streamingText}</ReactMarkdown>
            <span className="typing-cursor" />
          </div>
        </motion.div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
