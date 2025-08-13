import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('auth_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Research API
export const startResearch = (query, options = {}) => {
  return api.post('/research/start', { query, options });
};

export const getResearchStatus = (sessionId) => {
  return api.get(`/research/${sessionId}/status`);
};

export const pauseResearch = (sessionId) => {
  return api.put(`/research/${sessionId}/pause`);
};

export const resumeResearch = (sessionId) => {
  return api.put(`/research/${sessionId}/resume`);
};

export const cancelResearch = (sessionId) => {
  return api.delete(`/research/${sessionId}`);
};

export const getResearchSessions = () => {
  return api.get('/research/');
};

// Chat API
export const sendChatMessage = (message, sessionId = 'default') => {
  // The backend now expects the session_id in the body.
  return api.post('/chat/message', { message, session_id: sessionId });
};

export const getChatHistory = (sessionId) => {
  return api.get(`/chat/history/${sessionId}`);
};

export const clearChatHistory = (sessionId) => {
  return api.delete(`/chat/history/${sessionId}`);
};

// Reports API
export const getReports = () => {
  // The userId parameter is no longer supported.
  return api.get('/reports/');
};

export const getReport = (reportId) => {
  return api.get(`/reports/${reportId}`);
};

export const deleteReport = (reportId) => {
  return api.delete(`/reports/${reportId}`);
};

export default api;