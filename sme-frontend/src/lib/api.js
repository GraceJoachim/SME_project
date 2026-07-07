import axios from 'axios';
import { eligibility, insights, overview, profile, scoreBreakdown } from '../data/mockData';

const useMock = import.meta.env.VITE_USE_MOCK_DATA !== 'false';
export const isMock = useMock;

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 10000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API error', error);
    return Promise.reject(error);
  }
);

const wait = (payload) => new Promise((resolve) => setTimeout(() => resolve(payload), 250));

export const smeApi = {
  getOverview: () => useMock ? wait(overview) : api.get('/sme/overview').then((r) => r.data),
  getCreditScore: () => useMock ? wait(scoreBreakdown) : api.get('/sme/credit-score').then((r) => r.data),
  getInsights: () => useMock ? wait(insights) : api.get('/sme/insights').then((r) => r.data),
  getEligibility: () => useMock ? wait(eligibility) : api.get('/sme/eligibility').then((r) => r.data),
  getProfile: () => useMock ? wait(profile) : api.get('/sme/profile').then((r) => r.data),
  getTransactions: () => useMock ? wait([]) : api.get('/sme/transactions').then((r) => r.data),
  createTransaction: (payload) => useMock ? wait({ ok: true, message: 'Transaction captured', payload }) : api.post('/sme/transactions', payload).then((r) => r.data),
  validateReceipt: (file, fields = {}, force = false) => {
    if (useMock && !force) {
      return wait({
        ok: true,
        message: 'Receipt parsed successfully',
        parsed: {
          counterparty: 'Parsed customer name',
          amount: 1450000,
          paymentDate: '2026-05-15',
          orderType: 'Distributor',
          deliveryCompleted: 'Yes',
          notes: 'Receipt data was extracted as a proof-of-payment placeholder.',
          filename: file?.name || 'receipt.pdf',
          sizeBytes: file?.size || 0,
        },
        matches: fields ? { amount: true, paymentDate: true, counterparty: true } : {},
        matchScore: fields ? 100 : null,
      });
    }

    const formData = new FormData();
    formData.append('receipt', file);
    Object.keys(fields || {}).forEach((k) => {
      if (fields[k] !== undefined && fields[k] !== null) formData.append(k, String(fields[k]));
    });
    return api.post('/sme/transactions/validate-receipt', formData).then((r) => r.data);
  },
};
