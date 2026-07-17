import { useEffect, useState } from 'react';
import { AlertTriangle, ArrowUpRight, Sparkles, Inbox, Brain, Shield, Activity, Lightbulb } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

function EmptyState() {
  return (
    <div className='rounded-3xl border border-white/10 bg-slate-900/50 p-16 text-center'>
      <Inbox size={64} className='mx-auto text-slate-600' />
      <h3 className='mt-6 text-xl font-semibold text-white'>No insights yet</h3>
      <p className='mt-2 text-sm text-slate-400'>
        AI-powered insights will appear here once you add transactions.
      </p>
      <p className='mt-1 text-sm text-slate-500'>
        Go to <strong>Add Transaction</strong> to upload a receipt and get started.
      </p>
    </div>
  );
}

export default function InsightsPage() {
  const [items, setItems] = useState([]);
  const [mlData, setMlData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      smeApi.getInsights(),
      smeApi.getMLOverview().catch(() => null),
    ]).then(([insights, ml]) => {
      setItems(insights);
      setMlData(ml);
    }).catch((err) => console.error('Failed to load insights', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className='text-slate-300'>Loading insights...</div>;
  if (!items || items.length === 0) return <EmptyState />;

  const recommendations = mlData?.models?.recommendations || {};
  const creditRisk = mlData?.models?.credit_risk || {};
  const businessHealth = mlData?.models?.business_health || {};
  const fraudDetection = mlData?.models?.fraud_detection || {};

  return (
    <div>
      <SectionHeader
        eyebrow='AI explanations'
        title='Business insights translated into action'
        description='Perfect for displaying model explanations, SHAP summaries, or LLM-generated recommendations later.'
      />

      {/* ML Model Insights */}
      {mlData && (
        <div className='mb-6 grid gap-4 lg:grid-cols-3'>
          {/* Credit Risk Insights */}
          {creditRisk.credit_score > 0 && (
            <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
              <div className='flex items-center gap-3 mb-3'>
                <div className='rounded-2xl bg-teal-400/10 p-2'>
                  <Brain className='text-teal-400' size={20} />
                </div>
                <div>
                  <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Credit Risk</p>
                  <p className='text-lg font-bold text-white'>{creditRisk.credit_score}/100</p>
                </div>
              </div>
              <p className='text-xs text-slate-400'>
                {creditRisk.risk_category} risk • {(creditRisk.probability_of_default * 100).toFixed(1)}% default probability
              </p>
            </div>
          )}

          {/* Business Health Insights */}
          {businessHealth.health_score > 0 && (
            <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
              <div className='flex items-center gap-3 mb-3'>
                <div className='rounded-2xl bg-cyan-400/10 p-2'>
                  <Activity className='text-cyan-400' size={20} />
                </div>
                <div>
                  <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Business Health</p>
                  <p className='text-lg font-bold text-white'>{businessHealth.health_score}/100</p>
                </div>
              </div>
              <p className='text-xs text-slate-400'>
                {businessHealth.category} • {businessHealth.emoji}
              </p>
            </div>
          )}

          {/* Fraud Detection Insights */}
          <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
            <div className='flex items-center gap-3 mb-3'>
              <div className='rounded-2xl bg-amber-400/10 p-2'>
                <Shield className='text-amber-400' size={20} />
              </div>
              <div>
                <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Fraud Detection</p>
                <p className='text-lg font-bold text-white'>
                  {fraudDetection.suspicious_count > 0 ? `${fraudDetection.suspicious_count} Alerts` : 'Clean'}
                </p>
              </div>
            </div>
            <p className='text-xs text-slate-400'>
              {fraudDetection.high_risk_count > 0 ? `${fraudDetection.high_risk_count} high-risk` : 'No suspicious activity'}
            </p>
          </div>
        </div>
      )}

      {/* Recommendations */}
      {recommendations.recommendations && recommendations.recommendations.length > 0 && (
        <div className='mb-6 rounded-3xl border border-teal-400/20 bg-gradient-to-br from-slate-900/90 to-slate-800/90 p-6 shadow-glow'>
          <div className='flex items-center gap-3 mb-4'>
            <div className='rounded-2xl bg-teal-400/10 p-3'>
              <Lightbulb className='text-teal-400' size={24} />
            </div>
            <div>
              <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Personalized Recommendations</p>
              <p className='text-sm text-slate-300 mt-1'>{recommendations.summary}</p>
            </div>
          </div>
          <div className='grid gap-3 md:grid-cols-2 lg:grid-cols-3'>
            {recommendations.recommendations.slice(0, 6).map((rec, idx) => (
              <div key={rec.id || idx} className='rounded-2xl border border-white/10 bg-white/5 p-4'>
                <div className='flex items-start gap-2'>
                  <div className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    rec.priority === 'high' ? 'bg-red-400/10 text-red-200' :
                    rec.priority === 'medium' ? 'bg-amber-400/10 text-amber-200' :
                    'bg-blue-400/10 text-blue-200'
                  }`}>
                    {rec.priority}
                  </div>
                  <div className='flex-1'>
                    <p className='text-sm font-medium text-white'>{rec.title}</p>
                    <p className='text-xs text-slate-400 mt-1'>{rec.message}</p>
                    <p className='text-xs text-teal-300 mt-2'>{rec.impact}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Traditional Insights */}
      <div className='grid gap-5 lg:grid-cols-3'>
        {items.map((item, index) => (
          <div key={item.title} className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
            <div className={`inline-flex rounded-2xl p-3 ${index === 0 ? 'bg-emerald-400/10 text-emerald-300' : index === 1 ? 'bg-amber-400/10 text-amber-300' : 'bg-cyan-400/10 text-cyan-300'}`}>
              {index === 0 ? <Sparkles size={18} /> : index === 1 ? <AlertTriangle size={18} /> : <ArrowUpRight size={18} />}
            </div>
            <p className='mt-5 text-sm uppercase tracking-[0.2em] text-slate-400'>{item.tag}</p>
            <h3 className='mt-3 text-xl font-semibold text-white'>{item.title}</h3>
            <p className='mt-4 text-sm leading-7 text-slate-300'>{item.detail}</p>
          </div>
        ))}
      </div>
    </div>
  );
}