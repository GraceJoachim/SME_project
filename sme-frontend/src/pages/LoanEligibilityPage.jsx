import { useEffect, useState } from 'react';
import { CheckCircle2, Circle, TrendingUp, BarChart3, DollarSign, Info, Inbox, Brain, Shield } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

function formatCurrency(value) {
  if (!value) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

function EmptyState() {
  return (
    <div className='rounded-3xl border border-white/10 bg-slate-900/50 p-16 text-center'>
      <Inbox size={64} className='mx-auto text-slate-600' />
      <h3 className='mt-6 text-xl font-semibold text-white'>No loan data yet</h3>
      <p className='mt-2 text-sm text-slate-400'>
        Loan eligibility will be calculated once you add transactions.
      </p>
      <p className='mt-1 text-sm text-slate-500'>
        Go to <strong>Add Transaction</strong> to upload a receipt and get started.
      </p>
    </div>
  );
}

export default function LoanEligibilityPage() {
  const [data, setData] = useState(null);
  const [loanRec, setLoanRec] = useState(null);
  const [mlData, setMlData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      smeApi.getEligibility(),
      smeApi.getLoanRecommendation(),
      smeApi.getMLOverview().catch(() => null),
    ]).then(([eligData, recData, ml]) => {
      setData(eligData);
      setLoanRec(recData);
      setMlData(ml);
    }).catch((err) => console.error('Failed to load loan eligibility', err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className='text-slate-300'>Loading eligibility...</div>;
  if (!data || data.amount === 'TZS 0' || (data.checklist && data.checklist.length === 0)) return <EmptyState />;

  const loanEligibilityModel = mlData?.models?.loan_eligibility || {};
  const creditRisk = mlData?.models?.credit_risk || {};
  const businessHealth = mlData?.models?.business_health || {};

  return (
    <div>
      <SectionHeader
        eyebrow='Loan readiness'
        title='See how close you are to financing approval'
        description='Loan eligibility is calculated using median transaction value, not average, to reduce the impact of outliers.'
        action={<div className='rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-3 text-sm font-medium text-emerald-200'>{data.status} • confidence {data.confidence}</div>}
      />

      {/* ML Model Insights */}
      {(creditRisk.credit_score > 0 || businessHealth.health_score > 0) && (
        <div className='mb-6 grid gap-4 md:grid-cols-2'>
          {creditRisk.credit_score > 0 && (
            <div className='rounded-3xl border border-teal-400/20 bg-gradient-to-br from-slate-900/90 to-slate-800/90 p-6 shadow-glow'>
              <div className='flex items-center gap-3'>
                <div className='rounded-2xl bg-teal-400/10 p-3'>
                  <Brain className='text-teal-400' size={24} />
                </div>
                <div>
                  <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Credit Risk Score</p>
                  <p className='text-2xl font-bold text-white'>{creditRisk.credit_score}/100</p>
                  <p className='text-xs text-slate-400'>{creditRisk.risk_category} risk</p>
                </div>
              </div>
            </div>
          )}
          {businessHealth.health_score > 0 && (
            <div className='rounded-3xl border border-cyan-400/20 bg-gradient-to-br from-slate-900/90 to-slate-800/90 p-6 shadow-glow'>
              <div className='flex items-center gap-3'>
                <div className='rounded-2xl bg-cyan-400/10 p-3'>
                  <Shield className='text-cyan-400' size={24} />
                </div>
                <div>
                  <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Business Health</p>
                  <p className='text-2xl font-bold text-white'>{businessHealth.health_score}/100</p>
                  <p className='text-xs text-slate-400'>{businessHealth.category}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Loan Calculation Explanation */}
      {data.loanCalculation && (
        <div className='mb-6 rounded-3xl border border-blue-400/20 bg-blue-500/10 p-6 shadow-glow'>
          <div className='flex items-start gap-3'>
            <Info className='mt-1 text-blue-300' size={20} />
            <div>
              <h3 className='text-lg font-semibold text-white'>How your loan was calculated</h3>
              <p className='mt-2 text-sm text-slate-200'>
                Using <strong>Median Transaction Value</strong> instead of average to better represent normal business activity.
              </p>
              <div className='mt-4 rounded-2xl bg-slate-900/60 p-4 text-sm'>
                <p className='text-slate-300'>Calculation: <span className='font-mono text-teal-300'>{data.loanCalculation.baseCalculation}</span></p>
                <div className='mt-3 space-y-1 text-slate-400'>
                  {data.loanCalculation.confidenceFactors.map((factor, i) => (
                    <p key={i}>• {factor}</p>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Risk & Loan Recommendation */}
      {loanRec && loanRec.recommendedLoan > 0 && (
        <div className='mb-6 grid gap-4 md:grid-cols-2'>
          <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-5 shadow-panel'>
            <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Risk Assessment</p>
            <div className='mt-3 flex items-center gap-3'>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${
                loanRec.riskCategory === 'Low' ? 'bg-emerald-400/10 text-emerald-200' :
                loanRec.riskCategory === 'Medium' ? 'bg-amber-400/10 text-amber-200' :
                'bg-red-400/10 text-red-200'
              }`}>{loanRec.riskCategory}</span>
            </div>
            <p className='mt-3 text-sm text-slate-300'>{loanRec.riskReason}</p>
          </div>
          <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-5 shadow-panel'>
            <p className='text-xs uppercase tracking-[0.15em] text-slate-400'>Loan Recommendation</p>
            <p className='mt-3 text-2xl font-bold text-white'>{formatCurrency(loanRec.recommendedLoan)}</p>
            <p className='mt-1 text-sm text-slate-300'>Median transaction: {formatCurrency(loanRec.medianTransactionValue)}</p>
            <p className='mt-1 text-sm text-slate-400'>{loanRec.transactionCount} transactions recorded</p>
          </div>
        </div>
      )}

      <div className='grid gap-6 xl:grid-cols-[1fr_1fr]'>
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <p className='text-sm text-slate-400'>Current financing estimate</p>
          <h3 className='mt-3 text-5xl font-semibold text-white'>{data.amount}</h3>
          {data.maxAmount && (
            <p className='mt-2 text-sm text-slate-400'>Maximum limit: <span className='text-teal-300'>{data.maxAmount}</span></p>
          )}
          <p className='mt-4 text-sm text-slate-300'>The model believes your current records support this approximate financing range.</p>
          <div className='mt-8 space-y-4'>
            {data.checklist.map((item) => (
              <div key={item.task} className='flex items-start gap-3 rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200'>
                {item.done ? <CheckCircle2 className='mt-0.5 text-emerald-300' size={18} /> : <Circle className='mt-0.5 text-slate-500' size={18} />}
                <span>{item.task}</span>
              </div>
            ))}
          </div>
        </div>

        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Matching lender offers</h3>
          <div className='mt-6 space-y-4'>
            {data.offers.map((offer) => (
              <div key={offer.lender} className='rounded-3xl border border-white/10 bg-white/5 p-5'>
                <div className='flex flex-wrap items-center justify-between gap-3'>
                  <div>
                    <h4 className='text-lg font-semibold text-white'>{offer.lender}</h4>
                    <p className='mt-1 text-sm text-slate-400'>{offer.note}</p>
                  </div>
                  <div className='rounded-2xl bg-teal-500/10 px-4 py-2 text-sm text-teal-100'>Term {offer.term}</div>
                </div>
                <div className='mt-5 flex items-center justify-between text-sm text-slate-300'>
                  <span>Indicative rate</span>
                  <span className='font-semibold text-white'>{offer.rate}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}