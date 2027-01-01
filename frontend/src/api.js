const BASE = '/api';

function headers() {
  const h = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('dq_token');
  if (token) h['Authorization'] = `Bearer ${token}`;
  return h;
}

async function request(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, { headers: headers(), ...opts });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Request failed');
  }
  return res.json();
}

// Auth
export const register = (username, email, password) =>
  request('/auth/register', { method: 'POST', body: JSON.stringify({ username, email, password }) });

export const login = (username, password) =>
  request('/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) });

export const getMe = () => request('/auth/me');

// Config
export const getGameConfig = () => request('/game/config');

// Characters
export const createCharacter = (data) =>
  request('/characters', { method: 'POST', body: JSON.stringify(data) });

export const listCharacters = () => request('/characters');

export const getCharacter = (id) => request(`/characters/${id}`);

export const deleteCharacter = (id) =>
  request(`/characters/${id}`, { method: 'DELETE' });

// Sessions
export const createSession = (data) =>
  request('/sessions', { method: 'POST', body: JSON.stringify(data) });

export const listSessions = (status) =>
  request(`/sessions${status ? `?status=${status}` : ''}`);

export const getSession = (id) => request(`/sessions/${id}`);

export const endSession = (id) =>
  request(`/sessions/${id}/end`, { method: 'POST' });

// Game Actions
export const playerAction = (sessionId, action, actionType = 'free', target = null) =>
  request(`/sessions/${sessionId}/action`, {
    method: 'POST',
    body: JSON.stringify({ action, action_type: actionType, target }),
  });

export async function* streamAction(sessionId, action) {
  const res = await fetch(`${BASE}/sessions/${sessionId}/action/stream`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ action, action_type: 'free' }),
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop();
    for (const line of lines) {
      if (line.startsWith('data: ') && line !== 'data: [DONE]') {
        try {
          yield JSON.parse(line.slice(6));
        } catch { /* skip */ }
      }
    }
  }
}

// Combat
export const combatAction = (sessionId, action, spellName = null, itemId = null) =>
  request(`/sessions/${sessionId}/combat`, {
    method: 'POST',
    body: JSON.stringify({ action, spell_name: spellName, item_id: itemId }),
  });

// Inventory
export const getInventory = (sessionId) => request(`/sessions/${sessionId}/inventory`);

export const useItem = (sessionId, itemId) =>
  request(`/sessions/${sessionId}/inventory/${itemId}/use`, { method: 'POST' });

// World
export const getWorldState = (sessionId) => request(`/sessions/${sessionId}/world`);
export const getNpcs = (sessionId) => request(`/sessions/${sessionId}/npcs`);
export const getSessionSummary = (sessionId) => request(`/sessions/${sessionId}/summary`);

// History
export const getNarrativeHistory = (sessionId, limit = 50) =>
  request(`/sessions/${sessionId}/history?limit=${limit}`);

// Achievements & Leaderboard
export const getAchievements = (characterId) =>
  request(`/achievements${characterId ? `?character_id=${characterId}` : ''}`);

export const getLeaderboard = (limit = 20) => request(`/leaderboard?limit=${limit}`);

// Skills
export const getSkills = (charId) => request(`/characters/${charId}/skills`);
export const unlockSkill = (charId, skillKey) =>
  request(`/characters/${charId}/skills/unlock`, { method: 'POST', body: JSON.stringify({ skill_key: skillKey }) });

// Crafting
export const getRecipes = () => request('/crafting/recipes');
export const craftItem = (sessionId, recipeKey) =>
  request(`/sessions/${sessionId}/craft`, { method: 'POST', body: JSON.stringify({ recipe_key: recipeKey }) });

// Map & Travel
export const getMap = (sessionId) => request(`/sessions/${sessionId}/map`);
export const travel = (sessionId, targetRegion) =>
  request(`/sessions/${sessionId}/travel`, { method: 'POST', body: JSON.stringify({ target_region: targetRegion }) });

// Quests
export const getQuests = (sessionId) => request(`/sessions/${sessionId}/quests`);
export const generateQuest = (sessionId) =>
  request(`/sessions/${sessionId}/quests/generate`, { method: 'POST' });
export const progressQuest = (questId) =>
  request(`/quests/${questId}/progress`, { method: 'POST' });
export const completeQuest = (questId) =>
  request(`/quests/${questId}/complete`, { method: 'POST' });
export const abandonQuest = (questId) =>
  request(`/quests/${questId}/abandon`, { method: 'POST' });

// Weather
export const getWeather = (sessionId) => request(`/sessions/${sessionId}/weather`);
export const rest = (sessionId) =>
  request(`/sessions/${sessionId}/rest`, { method: 'POST' });

// Lore
export const getLore = (category) =>
  request(`/lore${category ? `?category=${category}` : ''}`);
export const getLoreProgress = () => request('/lore/progress');

// Guilds
export const createGuild = (name, description, emblem) =>
  request('/guilds', { method: 'POST', body: JSON.stringify({ name, description, emblem }) });
export const listGuilds = () => request('/guilds');
export const getMyGuild = () => request('/guilds/me');
export const getGuild = (id) => request(`/guilds/${id}`);
export const joinGuild = (id) =>
  request(`/guilds/${id}/join`, { method: 'POST' });
export const leaveGuild = (id) =>
  request(`/guilds/${id}/leave`, { method: 'POST' });
export const contributeGold = (id, gold) =>
  request(`/guilds/${id}/contribute`, { method: 'POST', body: JSON.stringify({ gold }) });
export const disbandGuild = (id) =>
  request(`/guilds/${id}`, { method: 'DELETE' });

// Trading
export const createTrade = (toUserId, toCharId, offeredItems, offeredGold, requestedItems, requestedGold) =>
  request('/trading/offer', {
    method: 'POST',
    body: JSON.stringify({
      to_user_id: toUserId, to_character_id: toCharId,
      offered_items: offeredItems, offered_gold: offeredGold,
      requested_items: requestedItems, requested_gold: requestedGold,
    }),
  });
export const getPendingTrades = () => request('/trading/pending');
export const acceptTrade = (id) => request(`/trading/${id}/accept`, { method: 'POST' });
export const declineTrade = (id) => request(`/trading/${id}/decline`, { method: 'POST' });
export const cancelTrade = (id) => request(`/trading/${id}/cancel`, { method: 'POST' });

// Analytics & Export
export const getUserAnalytics = () => request('/analytics/me');
export const getSessionAnalytics = (sessionId) => request(`/analytics/session/${sessionId}`);
export const exportCharacter = (charId) => request(`/characters/${charId}/export`);
export const importCharacter = (exportData) =>
  request('/characters/import', { method: 'POST', body: JSON.stringify({ export_data: exportData }) });

// Boss
export const getBossState = (sessionId) => request(`/sessions/${sessionId}/boss`);
export const attackBoss = (sessionId) =>
  request(`/sessions/${sessionId}/boss/attack`, { method: 'POST' });

// Party
export const createParty = (sessionId) =>
  request(`/sessions/${sessionId}/party/create`, { method: 'POST' });
export const getParty = (sessionId) => request(`/sessions/${sessionId}/party`);

// NPC Reputation
export const getNpcReputation = (sessionId) => request(`/sessions/${sessionId}/npc-reputation`);
