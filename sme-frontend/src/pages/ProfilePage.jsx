import { useEffect, useState } from 'react';
import { TrendingUp, DollarSign, BarChart3, PieChart } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

function formatCurrency(value) {
  if (!value) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

export default function ProfilePage() {
  const [data, setData] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [borrowing, setBorrowing] = useState(null);

  useEffect(() => {
    smeApi.getProfile().then(setData);
    smeApi.getTransactions().then((txns) => setTransactions(Array.isArray(txns) ? txns : []));
    smeApi.getBorrowingCapacity().then(setBorrowing);
  }, []);

  if (!data) return <div className='text-slate-300'>Loading profile...</div>;

  // Calculate transaction summaries
  const totalTransactionAmount = transactions.reduce((sum, t) => sum + (parseFloat(t.amount) || 0), 0);
  const streamBreakdown = {};
  transactions.forEach((t) => {
    const stream = t.orderType || 'Other';
    streamBreakdown[stream] = (streamBreakdown[stream] || 0) + (parseFloat(t.amount) || 0);
  });

  const contactInfo = data.contact || {};
  const connectedSources = data.connectedDataSources || [];

  return (
    <div>
      <SectionHeader
        eyebrow='Business profile'
        title='Profile and business activity'
        description='Your registration details, transaction history summary, and connected data sources.'
      />

      <div className='grid gap-6 xl:grid-cols-[1.2fr_0.8fr]'>
        {/* Left Column: Profile Info */}
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white mb-4'>Registration Information</h3>
          <div className='grid gap-4 md:grid-cols-2'>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Business Name</p>
              <p className='mt-1 text-white font-medium'>{data.businessName || '-'}</p>
            </div>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Industry / Sector</p>
              <p className='mt-1 text-white font-medium'>{data.sector || data.industry || '-'}</p>
            </div>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Location</p>
              <p className='mt-1 text-white font-medium'>{data.location || '-'}</p>
            </div>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Years in Business</p>
              <p className='mt-1 text-white font-medium'>{data.yearsInBusiness || '0'} years</p>
            </div>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Monthly Revenue</p>
              <p className='mt-1 text-white font-medium'>{data.monthlyRevenue || 'TZS 0'}</p>
            </div>
            <div className='rounded-2xl border border-white/10 bg-white/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Finance Health</p>
              <p className='mt-1 text-white font-medium'>{data.financeHealth || 'Unknown'}</p>
            </div>
          </div>

          {contactInfo.name && (
            <div className='mt-4 rounded-2xl border border-teal-400/20 bg-teal-400/5 p-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>Contact</p>
              <p className='mt-1 text-white font-medium'>{contactInfo.name}</p>
              <p className='text-sm text-slate-300'>{contactInfo.email}</p>
              <p className='text-sm text-slate-300'>{contactInfo.phone}</p>
            </div>
          )}
        </div>

        {/* Right Column: Transaction Summary */}
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white mb-4'>Transaction Summary</h3>
          
          <div className='rounded-2xl border border-blue-400/20 bg-blue-500/10 p-4 text-center'>
            <DollarSign className='mx-auto text-blue-300' size={24} />
            <p className='text-xs text-slate-400 mt-1'>Total Transacted</p>
            <p className='text-2xl font-bold text-white mt-1'>{formatCurrency(totalTransactionAmount)}</p>
            <p className='text-xs text-slate-400 mt-1'>{transactions.length} transactions recorded</p>
          </div>

          {Object.keys(streamBreakdown).length > 0 && (
            <div className='mt-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400 mb-2'>By Stream / Type</p>
              <div className='space-y-2'>
                {Object.entries(streamBreakdown).sort((a, b) => b[1] - a[1]).map(([stream, amount]) => (
                  <div key={stream} className='flex items-center justify-between rounded-xl bg-white/5 px-3 py-2'>
                    <div className='flex items-center gap-2'>
                      <PieChart size={14} className='text-teal-400' />
                      <span className='text-sm text-slate-200'>{stream}</span>
                    </div>
                    <span className='text-sm font-medium text-white'>{formatCurrency(amount)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {borrowing && (
            <div className='mt-4 rounded-2xl border border-emerald-400/20 bg-emerald-400/5 p-4'>
              <div className='flex items-center gap-2'>
                <TrendingUp size={16} className='text-emerald-400' />
                <p className='text-xs uppercase tracking-wider text-slate-400'>Borrowing Capacity</p>
              </div>
              <p className='mt-2 text-lg font-bold text-white'>{formatCurrency(borrowing.recommendedLoan)}</p>
              <p className='text-xs text-slate-400'>Confidence: {borrowing.confidenceScore?.toFixed(0)}%</p>
            </div>
          )}

          {connectedSources.length > 0 && (
            <div className='mt-4'>
              <p className='text-xs uppercase tracking-wider text-slate-400 mb-2'>Connected Sources</p>
              <div className='space-y-2'>
                {connectedSources.map((source) => (
                  <div key={source} className='rounded-xl border border-teal-400/20 bg-teal-400/10 px-3 py-2 text-xs text-teal-100'>{source}</div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
