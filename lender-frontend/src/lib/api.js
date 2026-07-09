import axios from 'axios';
import { analytics, getSmeById, overview, reports, smes } from '../data/mockData';

const preferMock = import.meta.env.VITE_USE_MOCK_DATA === 'true';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 10000,
});

const wait = (payload) => new Promise((resolve) => setTimeout(() => resolve(payload), 250));

const requestWithFallback = (liveRequest, fallbackData) => {
  if (preferMock) {
    return wait(fallbackData);
  }

  return liveRequest.catch(() => wait(fallbackData));
};

export const lenderApi = {
  getOverview: () => requestWithFallback(api.get('/lender/overview').then((r) => r.data), overview),
  getSmes: () => requestWithFallback(api.get('/lender/smes').then((r) => r.data), smes),
  getSmeDetail: (id) => requestWithFallback(api.get(`/lender/smes/${id}`).then((r) => r.data), getSmeById(id)),
  getAnalytics: () => requestWithFallback(api.get('/lender/analytics').then((r) => r.data), analytics),
  getReports: () => requestWithFallback(api.get('/lender/reports').then((r) => r.data), reports),
};
