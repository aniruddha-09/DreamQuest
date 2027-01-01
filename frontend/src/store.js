import { create } from 'zustand';

const useStore = create((set, get) => ({
  // Auth
  user: null,
  token: localStorage.getItem('dq_token'),
  setAuth: (user, token) => {
    localStorage.setItem('dq_token', token);
    set({ user, token });
  },
  logout: () => {
    localStorage.removeItem('dq_token');
    set({ user: null, token: null, activeSession: null, activeCharacter: null });
  },

  // Game config
  gameConfig: null,
  setGameConfig: (config) => set({ gameConfig: config }),

  // Characters
  characters: [],
  setCharacters: (chars) => set({ characters: chars }),
  activeCharacter: null,
  setActiveCharacter: (char) => set({ activeCharacter: char }),

  // Sessions
  sessions: [],
  setSessions: (sessions) => set({ sessions }),
  activeSession: null,
  setActiveSession: (session) => set({ activeSession: session }),

  // Game state
  narrative: [],
  addNarrative: (entry) => set((s) => ({ narrative: [...s.narrative, entry] })),
  setNarrative: (entries) => set({ narrative: entries }),
  clearNarrative: () => set({ narrative: [] }),

  streamingText: '',
  setStreamingText: (text) => set({ streamingText: text }),
  appendStreamingText: (chunk) => set((s) => ({ streamingText: s.streamingText + chunk })),
  isStreaming: false,
  setIsStreaming: (v) => set({ isStreaming: v }),

  choices: [],
  setChoices: (choices) => set({ choices }),

  inCombat: false,
  combatState: null,
  setInCombat: (v) => set({ inCombat: v }),
  setCombatState: (state) => set({ combatState: state, inCombat: !!state }),

  // Inventory
  inventory: [],
  setInventory: (items) => set({ inventory: items }),

  // Loading
  loading: false,
  setLoading: (v) => set({ loading: v }),
}));

export default useStore;
