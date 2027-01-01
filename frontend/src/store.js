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

  // Skills
  skillTree: null,
  setSkillTree: (tree) => set({ skillTree: tree }),

  // Map
  mapData: null,
  setMapData: (data) => set({ mapData: data }),

  // Quests
  quests: [],
  setQuests: (q) => set({ quests: q }),

  // Weather
  weather: null,
  setWeather: (w) => set({ weather: w }),

  // Lore
  lore: [],
  setLore: (l) => set({ lore: l }),

  // Guild
  guild: null,
  setGuild: (g) => set({ guild: g }),

  // Trades
  trades: [],
  setTrades: (t) => set({ trades: t }),

  // Boss
  bossState: null,
  setBossState: (b) => set({ bossState: b }),

  // Party
  party: null,
  setParty: (p) => set({ party: p }),

  // UI panels
  activePanel: 'narrative',
  setActivePanel: (p) => set({ activePanel: p }),

  // Loading
  loading: false,
  setLoading: (v) => set({ loading: v }),
}));

export default useStore;
