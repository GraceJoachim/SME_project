import { useEffect, useState } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Area, AreaChart, CartesianGrid } from 'recharts';
import { CheckCircle2, TrendingUp, BarChart3, DollarSign, Inbox, Shield, Activity, Brain } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import StatCard from '../components/StatCard';
import ChartCard from '../components/ChartCard';
import { smeApi } from '../lib/api';

const colors = ['#2dd4bf', '#38bdf8', '#f59e0b'];

function formatCurrency(value) {
  if (!value || value === 0) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

function BorrowingCapacityWidget({ data }) {
  if (!data || !data.recommendedLoan) return null;

  const confidenceColor = data.confidenceScore >= 70 ? 'text-emerald-300' : data.confidenceScore >= 40 ? 'text-amber-300' : 'text-red-300';
  const confidenceBg = data.confidenceScore >= 70 ? 'bg-emerald-400/10' : data.confidenceScore >= 40 ? 'bg-amber-400/10' : 'bg-red-400/10';

  return (
    <div className='rounded-3xl border border-teal-400/20 bg-gradient-to-br from-slate-900/90 to-slate-800/90 p-6 shadow-glow md:col-span-2'>
      <div className='flex items-start justify-between'>
        <div>
          <p className='text-sm uppercase tracking-[0.15em] text-teal-400'>Recommended Loan Amount</p>
          <h3 className='mt-3 text-4xl font-bold text-white'>{formatCurrency(data.recommendedLoan)}</h3>
          <p className='mt-4 text-sm text-slate-400'>Calculated using</p>
          <div className='mt-3 space-y-2'>
            {data.factors.map((factor) => (
              <div key={factor.name} className='flex items-center gap-2 text-sm'>
                <CheckCircle2 size={14} className={factor.value ? 'text-emerald-400' : 'text-slate-600'} />
                <span className={factor.value ? 'text-slate-200' : 'text-slate-500'}>{factor.description || factor.name}</span>
              </div>
            ))}
          </div>
        </div>
        <div className={`rounded-2xl ${confidenceBg} px-4 py-3 text-center`}>
          <p className={`text-2xl font-bold ${confidenceColor}`}>{data.confidenceScore.toFixed(0)}%</p>
          <p className='text-xs text-slate-400 mt-1'>confidence</p>
        </div>
      </div>

      <div className='mt-6 grid grid-cols-3 gap-4 border-t border-white/10 pt-5'>
        <div>
          <p className='text-xs text-slate-500'>Maximum limit</p>
          <p className='mt-1 text-sm font-semibold text-white'>{formatCurrency(data.maxBorrowingLimit)}</p>
        </div>
        <div>
          <p className='text-xs text-slate-500'>Median transaction</p>
          <p className='mt-1 text-sm font-semibold text-white'>{formatCurrency(data.medianTransactionValue)}</p>
        </div>
        <div>
          <p className='text-xs text-slate-500'>Transactions</p>
          <p className='mt-1 text-sm font-semibold text-white'>{data.transactionCount}</p>
        </div>
      </div>
    </div>
  );
}

function EmptyDashboard() {
  return (
    <div className='rounded-3xl border border-white/10 bg-slate-900/50 p-16 text-center'>
      <Inbox size={64} className='mx-auto text-slate-600' />
      <h3 className='mt-6 text-xl font-semibold text-white'>No transactions yet</h3>
      <p className='mt-2 text-sm text-slate-400'>
        Your dashboard will display real metrics once you add your first transaction.
      </p>
      <p className='mt-1 text-sm text-slate-500'>
        Go to <strong>Add Transaction</strong> to upload a receipt and get started.
      </p>
    </div>
  );
}

function MLInsightsWidget({ mlData }) {
  if (!mlData) return null;
  
  const summary = mlData.summary || {};
  const models = mlData.models || {};
  const explanations = mlData.explanations || {};
  
  const creditRisk = models.credit_risk || {};
  const businessHealth = models.business_health || {};
  const fraudDetection = models.fraud_detection || {};
  const recommendations = models.recommendations || {};
  
  const creditExplanation = explanations.credit_risk || {};
  const healthExplanation = explanations.business_health || {};
  
  return (
    <div className='mt-6 grid gap-6 xl:grid-cols-3'>
      {/* Credit Risk Score */}
      {creditRisk.credit_score > 0 && (
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='flex items-center gap-3 mb-4'>
            <div className='rounded-2xl bg-teal-400/10 p-3'>
              <Brain className='text-teal-400' size={24} />
            </div>
            <div>
              <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Credit Risk Score</p>
              <p className='text-2xl font-bold text-white'>{creditRisk.credit_score}/100</p>
            </div>
          </div>
          <div className='space-y-2'>
            <div className='flex items-center justify-between text-sm'>
              <span className='text-slate-400'>Risk Category</span>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${
                creditRisk.risk_category === 'Low' ? 'bg-emerald-400/10 text-emerald-200' :
                creditRisk.risk_category === 'Medium' ? 'bg-amber-400/10 text-amber-200' :
                'bg-red-400/10 text-red-200'
              }`}>{creditRisk.risk_category}</span>
            </div>
            <div className='flex items-center justify-between text-sm'>
              <span className='text-slate-400'>Default Probability</span>
              <span className='text-white font-medium'>{(creditRisk.probability_of_default * 100).toFixed(1)}%</span>
            </div>
            <div className='flex items-center justify-between text-sm'>
              <span className='text-slate-400'>Model Confidence</span>
              <span className='text-white font-medium'>{(creditRisk.model_confidence * 100).toFixed(0)}%</span>
            </div>
          </div>
          {creditExplanation.positive_factors && creditExplanation.positive_factors.length > 0 && (
            <div className='mt-4'>
              <p className='text-xs text-slate-400 mb-2'>Top Positive Factor</p>
              <p className='text-sm text-emerald-300'>{creditExplanation.positive_factors[0]?.factor}</p>
            </div>
          )}
        </div>
      )}
      
      {/* Business Health Score */}
      {businessHealth.health_score > 0 && (
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='flex items-center gap-3 mb-4'>
            <div className='rounded-2xl bg-cyan-400/10 p-3'>
              <Activity className='text-cyan-400' size={24} />
            </div>
            <div>
              <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Business Health</p>
              <p className='text-2xl font-bold text-white'>{businessHealth.health_score}/100</p>
            </div>
          </div>
          <div className='space-y-2'>
            <div className='flex items-center justify-between text-sm'>
              <span className='text-slate-400'>Category</span>
              <span className='text-white font-medium'>{businessHealth.category}</span>
            </div>
            {healthExplanation.strongest_area && (
              <div className='text-sm'>
                <p className='text-slate-400'>Strongest: <span className='text-emerald-300'>{healthExplanation.strongest_area.component}</span></p>
              </div>
            )}
            {healthExplanation.weakest_area && (
              <div className='text-sm'>
                <p className='text-slate-400'>Needs Work: <span className='text-amber-300'>{healthExplanation.weakest_area.component}</span></p>
              </div>
            )}
          </div>
        </div>
      )}
      
      {/* Fraud Detection & Recommendations */}
      <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
        <div className='flex items-center gap-3 mb-4'>
          <div className='rounded-2xl bg-amber-400/10 p-3'>
            <Shield className='text-amber-400' size={24} />
          </div>
          <div>
            <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Security & Insights</p>
            <p className='text-2xl font-bold text-white'>
              {fraudDetection.suspicious_count > 0 ? `${fraudDetection.suspicious_count} Alerts` : 'Clean'}
            </p>
          </div>
        </div>
        <div className='space-y-2'>
          {recommendations.recommendations && recommendations.recommendations.length > 0 && (
            <div>
              <p className='text-xs text-slate-400 mb-2'>Top Recommendation</p>
              <p className='text-sm text-cyan-300'>{recommendations.recommendations[0]?.title}</p>
            </div>
          )}
          {recommendations.summary && (
            <p className='text-xs text-slate-500 mt-2'>{recommendations.summary}</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [borrowingData, setBorrowingData] = useState(null);
  const [mlData, setMlData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      smeApi.getOverview(),
      smeApi.getBorrowingCapacity(),
      smeApi.getMLOverview().catch(() => null),
    ]).then(([overviewData, borrowing, ml]) => {
      setData(overviewData);
      setBorrowingData(borrowing);
      setMlData(ml);
    }).catch((err) => {
      console.error('Failed to load dashboard data', err);
    }).finally(() => {
      setLoading(false);
    });
  }, []);

  if (loading) return <div className='text-slate-300'>Loading dashboard...</div>;
  if (!data) return <EmptyDashboard />;

  const hasTransactions = data.metrics?.some((m) => parseInt(m.value) > 0) || data.score > 0;
  if (!hasTransactions) return <EmptyDashboard />;

  return (
    <div>
      <SectionHeader
        eyebrow='Business health overview'
        title={`${data.ownerName || 'Your'}, your business is looking ${(data.riskLevel || 'medium').toLowerCase()}`}
        description='A clean view of your performance, payment discipline, and financing readiness—based on your actual transaction data.'
        action={
          data.eligibility ? (
            <div className='rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-3 text-sm font-medium text-emerald-200'>{data.eligibility}</div>
          ) : null
        }
      />

      {/* ML Insights Widget */}
      {mlData && <MLInsightsWidget mlData={mlData} />}

      {/* Borrowing Capacity Widget */}
      {borrowingData && borrowingData.recommendedLoan > 0 && (
        <div className='mb-6'>
          <BorrowingCapacityWidget data={borrowingData} />
        </div>
      )}

      <div className='grid gap-4 md:grid-cols-2 xl:grid-cols-4'>
        {data.metrics.map((item) => (
          <StatCard
            key={item.label}
            label={item.label}
            value={item.value || '0'}
            delta={item.delta || ''}
          />
        ))}
      </div>

      {data.transactionTrend && data.paymentBehavior && (
        <div className='mt-6 grid gap-6 xl:grid-cols-[1.5fr_1fr]'>
          <ChartCard title='Transaction trend' description='Rising consistency gives the model stronger evidence of reliable business activity.'>
            <ResponsiveContainer width='100%' height='100%'>
              <AreaChart data={data.transactionTrend}>
                <defs>
                  <linearGradient id='fillTrend' x1='0' y1='0' x2='0' y2='1'>
                    <stop offset='5%' stopColor='#14b8a6' stopOpacity={0.8} />
                    <stop offset='95%' stopColor='#14b8a6' stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke='rgba(148,163,184,0.14)' vertical={false} />
                <XAxis dataKey='month' tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <Tooltip />
                <Area type='monotone' dataKey='value' stroke='#2dd4bf' fill='url(#fillTrend)' strokeWidth={3} />
              </AreaChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title='Payment behavior' description='Late-payment patterns strongly influence the score and default probability.'>
            <ResponsiveContainer width='100%' height='100%'>
              <PieChart>
                <Pie data={data.paymentBehavior} dataKey='value' innerRadius={70} outerRadius={100} paddingAngle={4}>
                  {data.paymentBehavior.map((entry, index) => <Cell key={entry.name} fill={colors[index % colors.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}

      {data.aiInsights && data.aiInsights.length > 0 && (
        <div className='mt-6 rounded-3xl border border-white/10 bg-slate-900/70 p-6 shadow-panel'>
          <SectionHeader eyebrow='AI insights' title='What the model is seeing right now' description='Based on your latest transaction data.' />
          <div className='grid gap-4 lg:grid-cols-3'>
            {data.aiInsights.map((item) => (
              <div key={item} className='rounded-3xl border border-white/10 bg-white/5 p-5 text-sm text-slate-300'>
                {item}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}