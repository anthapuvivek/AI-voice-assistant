// services/chatservice.js
import { request } from './api';

export const chatService = {
  // Public chat interface
  sendChatMessage: async (message, useRag = false) => {
    return request('/chat/', {
      method: 'POST',
      body: JSON.stringify({ message, use_rag: useRag }),
    });
  },

  // Auth Operations
  login: async (username, password) => {
    const data = await request('/admin/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    if (data && data.access_token) {
      localStorage.setItem('admin_token', data.access_token);
    }
    return data;
  },

  register: async (username, password) => {
    const data = await request('/admin/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    if (data && data.access_token) {
      localStorage.setItem('admin_token', data.access_token);
    }
    return data;
  },

  getMe: async () => {
    return request('/admin/me');
  },

  logout: () => {
    localStorage.removeItem('admin_token');
  },

  // Calls logs & transcripts
  getCalls: async (statusFilter = null) => {
    const query = statusFilter ? `?status_filter=${statusFilter}` : '';
    return request(`/admin/calls${query}`);
  },

  getCallTranscript: async (callId) => {
    return request(`/admin/calls/${callId}/transcript`);
  },

  // Aggregated Analytics
  getAnalytics: async () => {
    return request('/admin/analytics');
  },

  // Department extensions forwarding
  getDepartments: async () => {
    return request('/admin/departments');
  },

  addDepartment: async (name, phoneNumber) => {
    return request('/admin/departments', {
      method: 'POST',
      body: JSON.stringify({ name, phone_number: phoneNumber }),
    });
  },

  updateDepartment: async (id, name, phoneNumber) => {
    return request(`/admin/departments/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ name, phone_number: phoneNumber }),
    });
  },

  deleteDepartment: async (id) => {
    return request(`/admin/departments/${id}`, {
      method: 'DELETE',
    });
  },
};
export default chatService;
