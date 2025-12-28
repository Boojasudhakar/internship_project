// Minimal frontend API wrapper for the backend server
// Configure your server URL (default localhost:4000)
(function(){
  const API_BASE = (localStorage.getItem('apiBase')) || (location.origin.startsWith('http') ? location.origin : 'http://localhost:4000');
  function getToken() { return localStorage.getItem('authToken') || ''; }
  function setToken(t) { if (t) localStorage.setItem('authToken', t); }
  async function apiFetch(path, opts = {}) {
    const headers = Object.assign({ 'Content-Type': 'application/json' }, opts.headers || {});
    const token = getToken();
    if (token) headers['Authorization'] = 'Bearer ' + token;
    const res = await fetch(API_BASE + path, Object.assign({}, opts, { headers }));
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || ('HTTP ' + res.status));
    }
    return res.json();
  }

  const api = {
  // Auth
  async register({ firstName, lastName, email, password }) {
    const data = await apiFetch('/api/auth/register', { method: 'POST', body: JSON.stringify({ firstName, lastName, email, password }) });
    setToken(data.token); return data;
  },
  async login({ email, password }) {
    const data = await apiFetch('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
    setToken(data.token); return data;
  },

  // Users
  async me() { return apiFetch('/api/users/me'); },
  async updateMe(payload) { return apiFetch('/api/users/me', { method: 'PUT', body: JSON.stringify(payload) }); },
  async uploadResumeBase64({ resumeData, resumeName }) {
    return apiFetch('/api/users/me/resume', { method: 'POST', body: JSON.stringify({ resumeData, resumeName }) });
  },

  // Tests
  async createAttempt({ score, total, percentage, date }) {
    return apiFetch('/api/tests', { method: 'POST', body: JSON.stringify({ score, total, percentage, date }) });
  },
  async myAttempts() { return apiFetch('/api/tests/me'); },

  // Questions
  async getQuestions({ skills = [], limit = 10 } = {}) {
    const qs = new URLSearchParams();
    if (skills && skills.length) qs.set('skills', skills.map(s => String(s).toLowerCase()).join(','));
    if (limit) qs.set('limit', String(limit));
    return apiFetch('/api/questions' + (qs.toString() ? ('?' + qs.toString()) : ''));
  },
  async answerQuestion({ questionId, selectedIndex }) {
    return apiFetch('/api/questions/answer', { method: 'POST', body: JSON.stringify({ questionId, selectedIndex }) });
  },
  async resetServedQuestions() {
    return apiFetch('/api/questions/reset-served', { method: 'POST' });
  },

  // Applications
  async apply(company) { return apiFetch('/api/applications', { method: 'POST', body: JSON.stringify({ company }) }); },
  async myApplications() { return apiFetch('/api/applications/me'); }
  };
  window.api = api;
})();
