export const overview = {
  stats: [
    { label: 'Total SMEs', value: '1,248', delta: '+62 this month' },
    { label: 'Low-risk SMEs', value: '712', delta: '57% of portfolio' },
    { label: 'Total Lending Capacity', value: 'TZS 45.2B', delta: 'Across all SMEs' },
    { label: 'Avg Confidence', value: '74.6%', delta: 'Loan recommendation confidence' },
  ],
  riskTrend: [
    { month: 'Oct', low: 410, medium: 220, high: 96 },
    { month: 'Nov', low: 430, medium: 218, high: 92 },
    { month: 'Dec', low: 451, medium: 223, high: 86 },
    { month: 'Jan', low: 495, medium: 210, high: 74 },
    { month: 'Feb', low: 532, medium: 204, high: 61 },
    { month: 'Mar', low: 572, medium: 199, high: 49 },
  ],
  distribution: [
    { name: 'Low risk', value: 57 },
    { name: 'Medium risk', value: 39 },
    { name: 'High risk', value: 4 },
  ],
  recommendations: [
    'Portfolio has 712 low-risk, 487 medium-risk, and 49 high-risk SMEs.',
    'Total recommended lending capacity across all SMEs: TZS 45.2B.',
    'Average loan confidence score is 74.6% across the portfolio.',
  ],
};

export const smes = [
  { id: '1', name: 'Grace Supply Hub', region: 'Dar es Salaam', sector: 'Wholesale', score: 81, risk: 'Low', defaultProbability: '12%', recommendation: 'Approve', recommendedLoan: 8500000, confidence: 84, medianTransaction: 2450000, transactionCount: 47 },
  { id: '2', name: 'Mwanzo Traders', region: 'Arusha', sector: 'Retail', score: 66, risk: 'Medium', defaultProbability: '26%', recommendation: 'Review', recommendedLoan: 4200000, confidence: 62, medianTransaction: 1800000, transactionCount: 23 },
  { id: '3', name: 'Kilimo Link', region: 'Morogoro', sector: 'Agri supply', score: 72, risk: 'Low', defaultProbability: '19%', recommendation: 'Approve', recommendedLoan: 6000000, confidence: 78, medianTransaction: 2200000, transactionCount: 35 },
  { id: '4', name: 'Upendo Distributors', region: 'Mwanza', sector: 'Distribution', score: 54, risk: 'High', defaultProbability: '41%', recommendation: 'Reject', recommendedLoan: 1500000, confidence: 35, medianTransaction: 900000, transactionCount: 8 },
  { id: '5', name: 'Safi Stores', region: 'Dodoma', sector: 'Retail', score: 69, risk: 'Medium', defaultProbability: '24%', recommendation: 'Review', recommendedLoan: 3800000, confidence: 58, medianTransaction: 1600000, transactionCount: 19 },
];

export const analytics = {
  byRegion: [
    { region: 'Dar', score: 78 },
    { region: 'Arusha', score: 72 },
    { region: 'Mwanza', score: 63 },
    { region: 'Dodoma', score: 68 },
    { region: 'Morogoro', score: 75 },
  ],
  behavioralClusters: [
    { cluster: 'Reliable suppliers', count: 442 },
    { cluster: 'Seasonal traders', count: 289 },
    { cluster: 'At-risk distributors', count: 104 },
    { cluster: 'Emerging growers', count: 226 },
  ],
  anomalySignals: [
    { name: 'Fake transaction suspicion', value: 12 },
    { name: 'Unusual volume spikes', value: 31 },
    { name: 'Repeated payment delays', value: 58 },
  ],
};

export const reports = [
  { title: 'Monthly credit risk outlook', date: 'March 2026', summary: 'Default risk fell by 14% due to better payment patterns.' },
  { title: 'Regional lending opportunity report', date: 'Q1 2026', summary: 'Dar and Morogoro show the strongest loan-readiness growth.' },
  { title: 'Model explainability summary', date: 'March 2026', summary: 'Payment timeliness and transaction consistency remain the top approval drivers.' },
];

export const getSmeById = (id) => {
  const base = smes.find((item) => item.id === id) || smes[0];
  return {
    ...base,
    timeline: [
      { month: 'Oct', score: 68, transactions: 26 },
      { month: 'Nov', score: 70, transactions: 31 },
      { month: 'Dec', score: 71, transactions: 28 },
      { month: 'Jan', score: 75, transactions: 36 },
      { month: 'Feb', score: 78, transactions: 41 },
      { month: 'Mar', score: 81, transactions: 47 },
    ],
    factors: [
      { factor: 'Payment Timeliness', weight: 92 },
      { factor: 'Transaction Consistency', weight: 79 },
      { factor: 'Delivery Success', weight: 88 },
      { factor: 'Repeat Buyer Ratio', weight: 74 },
    ],
    explanation: 'Low Risk - Business has 47 transactions with 91% on-time payment rate and 94% delivery success. Median Transaction: TZS 2.5M. Recommended Loan: TZS 8.5M. Loan Confidence: 84%. Recommendation: Proceed with loan at recommended amount.',
    activity: [
      { label: 'Recent transactions', value: '47 this month' },
      { label: 'On-time payment rate', value: '91%' },
      { label: 'Detected anomalies', value: '1 minor flag' },
      { label: 'Decision confidence', value: '88%' },
    ],
    riskReason: 'Business has 47 transactions with 91% on-time payment rate and 94% delivery success.',
    riskFactors: [
      { name: 'Business Age', value: 60, detail: '4 years in business' },
      { name: 'Payment Behavior', value: 91, detail: '91% on-time payments' },
      { name: 'Transaction Consistency', value: 79, detail: '47 total transactions' },
      { name: 'Customer Diversity', value: 75, detail: '5 unique customers' },
      { name: 'Delivery Success', value: 94, detail: '94% delivery completion' },
    ],
    loanRecommendation: {
      recommendedLoan: 8500000,
      maxBorrowingLimit: 11050000,
      confidenceScore: 84,
      medianTransactionValue: 2450000,
      transactionCount: 47,
      cashFlow: 9800000,
      businessTurnover: 114300000,
      revenueStability: 72.5,
      factors: [
        { name: 'Transaction Count', value: 100, description: '47 transactions recorded' },
        { name: 'Revenue Stability', value: 73, description: '72.5% stability score' },
        { name: 'Payment Consistency', value: 91, description: '91% on-time payments' },
        { name: 'Median Transaction', value: 25, description: 'TZS 2.5M' },
      ],
    },
    riskAssessment: {
      riskCategory: 'Low',
      riskReason: 'Business has 47 transactions with 91% on-time payment rate and 94% delivery success.',
      riskScore: 82.5,
      riskFactors: [
        { name: 'Business Age', value: 60, detail: '4 years in business' },
        { name: 'Payment Behavior', value: 91, detail: '91% on-time payments' },
        { name: 'Transaction Consistency', value: 79, detail: '47 total transactions' },
        { name: 'Customer Diversity', value: 75, detail: '5 unique customers' },
        { name: 'Delivery Success', value: 94, detail: '94% delivery completion' },
      ],
    },
    transactions: [
      { id: 1, counterparty: 'Kariakoo Retailers', amount: 2450000, paymentDate: '2026-02-07', paymentStatus: 'Paid', orderType: 'Distributor' },
      { id: 2, counterparty: 'Mwanza Mini Mart', amount: 1850000, paymentDate: '2026-02-28', paymentStatus: 'Paid', orderType: 'Retailer' },
      { id: 3, counterparty: 'Coastal Fresh Stores', amount: 3100000, paymentDate: '2026-03-06', paymentStatus: 'Paid', orderType: 'Distributor' },
      { id: 4, counterparty: 'Arusha Goods Link', amount: 1250000, paymentDate: '2026-04-08', paymentStatus: 'Late', orderType: 'Supplier' },
      { id: 5, counterparty: 'Dodoma Trade House', amount: 2780000, paymentDate: '2026-04-04', paymentStatus: 'Paid', orderType: 'Distributor' },
    ],
    ocrDocuments: [],
  };
};