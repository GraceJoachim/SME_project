import axios from 'axios';

const getStoredUser = () => {
  try {
    return JSON.parse(localStorage.getItem('smeUser') || 'null');
  } catch {
    return null;
  }
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 15000,
});

api.interceptors.request.use((config) => {
  const user = getStoredUser();
  if (user?.email) {
    config.headers = {
      ...config.headers,
      'X-User-Email': user.email,
    };
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API error', error);
    return Promise.reject(error);
  }
);

export const smeApi = {
  getOverview: () => api.get('/sme/overview').then((r) => r.data),

  getCreditScore: () => api.get('/sme/credit-score').then((r) => r.data),

  getInsights: () => api.get('/sme/insights').then((r) => r.data),

  getEligibility: () => api.get('/sme/eligibility').then((r) => r.data),

  getProfile: () => api.get('/sme/profile').then((r) => r.data),

  getTransactions: () => api.get('/sme/transactions').then((r) => r.data),

  getTransaction: (id) => api.get(`/sme/transactions/${id}`).then((r) => r.data),

  createTransaction: (payload) => api.post('/sme/transactions', payload).then((r) => r.data),

  updateTransaction: (id, payload) => api.put(`/sme/transactions/${id}`, payload).then((r) => r.data),

  deleteTransaction: (id) => api.delete(`/sme/transactions/${id}`).then((r) => r.data),

  getBorrowingCapacity: () => api.get('/sme/borrowing-capacity').then((r) => r.data),

  getLoanRecommendation: () => api.get('/sme/loan-recommendation').then((r) => r.data),

  validateReceipt: (file, fields = {}) => {
    const formData = new FormData();
    formData.append('receipt', file);
    Object.keys(fields || {}).forEach((k) => {
      if (fields[k] !== undefined && fields[k] !== null) formData.append(k, String(fields[k]));
    });
    return api.post('/sme/transactions/validate-receipt', formData).then((r) => r.data);
  },

  // New ML-powered endpoints
  getMLOverview: () => api.get('/sme/ml/overview').then((r) => r.data),

  getRecommendations: () => api.get('/sme/ml/recommendations').then((r) => r.data),

  getFraudCheck: (transactionId) => api.get(`/sme/ml/fraud-check/${transactionId}`).then((r) => r.data),

  getMLModels: () => api.get('/ml/models').then((r) => r.data),

  getMLHealth: () => api.get('/ml/health').then((r) => r.data),
};