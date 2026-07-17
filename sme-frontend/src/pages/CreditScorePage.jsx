import { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis, LineChart, Line } from 'recharts';
import { Inbox, Brain, TrendingUp, AlertTriangle } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

const colors = ['#2dd4bf', '#5eead4', '#38bdf8', '#f59e0b'];

function EmptyState() {
  return (
    <div className='rounded-3xl border border-white/10 bg-slate-900/50 p-16 text-center'>
      <Inbox size={64} className='mx-auto text-slate-600' />
      <h3 className='mt-6 text-xl font-semibold text-white'>No credit score data yet</h3>
      <p className='mt-2 text-sm text-slate-400'>
        Your credit score will be calculated once you add transactions.
      </p>
      <p className='mt-1 text-sm text-slate-500'>
        Go to <strong>Add Transaction</strong> to upload a receipt and get started.
      </p>
    </div>
  );
}

export default function CreditScorePage() {
  const [data, setData] = useState(null);
  const [mlData, setMlData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      smeApi.getCreditScore(),
      smeApi.getMLOverview().catch(() => null),
    ]).then(([scoreData, ml]) => {
      setData(scoreData);
      setMlData(ml);
    }).catch((err) => console.error('Failed to load credit score', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className='text-slate-300'>Loading score...</div>;
  if (!data || data.score === 0) return <EmptyState />;

  const creditExplanation = mlData?.explanations?.credit_risk || {};
  const creditRisk = mlData?.models?.credit_risk || {};

  return (
    <div>
      <SectionHeader
        eyebrow='Credit score breakdown'
        title='Understand why your business score looks this way'
        description='This page is designed for explainability so lenders and SMEs can both understand model output.'
        action={<div className='rounded-2xl border border-orange-400/20 bg-orange-400/10 px-4 py-3 text-sm text-orange-100'>Default probability: {(data.probabilityOfDefault * 100).toFixed(0)}%</div>}
      />

      {/* ML Model Insights */}
      {creditRisk.credit_score > 0 && (
        <div className='mb-6 rounded-3xl border border-teal-400/20 bg-gradient-to-br from-slate-900/90 to-slate-800/90 p-6 shadow-glow'>
          <div className='flex items-start justify-between'>
            <div className='flex items-center gap-3'>
              <div className='rounded-2xl bg-teal-400/10 p-3'>
                <Brain className='text-teal-400' size={24} />
              </div>
              <div>
                <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>AI Model Confidence</p>
                <p className='text-2xl font-bold text-white'>{(creditRisk.model_confidence * 100).toFixed(0)}%</p>
              </div>
            </div>
            <div className='rounded-2xl bg-teal-400/10 px-4 py-2 text-center'>
              <p className='text-xs text-slate-400'>Risk Category</p>
              <p className={`text-lg font-bold ${
                creditRisk.risk_category === 'Low' ? 'text-emerald-300' :
                creditRisk.risk_category === 'Medium' ? 'text-amber-300' :
                'text-red-300'
              }`}>{creditRisk.risk_category}</p>
            </div>
          </div>
        </div>
      )}

      <div className='grid gap-6 xl:grid-cols-[0.9fr_1.1fr]'>
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <p className='text-sm text-slate-400'>Current score</p>
          <div className='mt-4 flex items-end gap-3'>
            <span className='text-7xl font-semibold text-white'>{data.score}</span>
            <span className='mb-3 rounded-full border border-emerald-400/20 bg-emerald-400/10 px-3 py-1 text-sm text-emerald-200'>Healthy range</span>
          </div>
          <p className='mt-6 text-sm text-slate-300'>Your strongest factor is payment timeliness. The model also likes your delivery success and transaction consistency.</p>
          
          {/* Explanation Factors */}
          {creditExplanation.positive_factors && creditExplanation.positive_factors.length > 0 && (
            <div className='mt-6 space-y-3'>
              <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Positive Factors</p>
              {creditExplanation.positive_factors.slice(0, 3).map((factor, idx) => (
                <div key={idx} className='flex items-start gap-2 rounded-xl border border-emerald-400/10 bg-emerald-400/5 p-3'>
                  <TrendingUp size={16} className='text-emerald-400 mt-0.5 flex-shrink-0' />
                  <div>
                    <p className='text-sm font-medium text-white'>{factor.factor}</p>
                    <p className='text-xs text-slate-400 mt-1'>{factor.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
          
          {creditExplanation.negative_factors && creditExplanation.negative_factors.length > 0 && (
            <div className='mt-4 space-y-3'>
              <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Areas for Improvement</p>
              {creditExplanation.negative_factors.slice(0, 2).map((factor, idx) => (
                <div key={idx} className='flex items-start gap-2 rounded-xl border border-amber-400/10 bg-amber-400/5 p-3'>
                  <AlertTriangle size={16} className='text-amber-400 mt-0.5 flex-shrink-0' />
                  <div>
                    <p className='text-sm font-medium text-white'>{factor.factor}</p>
                    <p className='text-xs text-slate-400 mt-1'>{factor.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Factor contribution</h3>
          <div className='mt-6 h-80'>
            <ResponsiveContainer width='100%' height='100%'>
              <BarChart data={data.factors} layout='vertical' margin={{ left: 30 }}>
                <CartesianGrid stroke='rgba(148,163,184,0.14)' horizontal={false} />
                <XAxis type='number' tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis dataKey='name' type='category' tick={{ fill: '#cbd5e1' }} axisLine={false} tickLine={false} width={130} />
                <Tooltip />
                <Bar dataKey='value' radius={[0, 14, 14, 0]}>
                  {data.factors.map((entry, index) => <Cell key={entry.name} fill={colors[index % colors.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className='mt-6 rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
        <h3 className='text-lg font-semibold text-white'>Score trend over time</h3>
        <div className='mt-6 h-80'>
          <ResponsiveContainer width='100%' height='100%'>
            <LineChart data={data.history}>
              <CartesianGrid stroke='rgba(148,163,184,0.14)' vertical={false} />
              <XAxis dataKey='month' tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
              <Tooltip />
              <Line dataKey='score' stroke='#2dd4bf' strokeWidth={3} dot={{ fill: '#2dd4bf', r: 5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}