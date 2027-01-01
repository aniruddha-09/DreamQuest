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
