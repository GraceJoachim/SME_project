import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { BarChart, Bar, CartesianGrid, LineChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Info, TrendingUp, AlertTriangle, CheckCircle2, DollarSign, PieChart, Building2, MapPin, Phone, Mail, Calendar } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { lenderApi } from '../lib/api';

function formatCurrency(value) {
  if (!value) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

export default function SmeDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState(null);

  useEffect(() => {
    lenderApi.getSmeDetail(id).then(setData);
  }, [id]);

  if (!data) return <div className='text-slate-300'>Loading SME profile...</div>;

  const loanRec = data.loanRecommendation;
  const riskAssess = data.riskAssessment;
  const recentTransactions = data.transactions || [];

  // Calculate transaction summaries
  const totalTransactionAmount = recentTransactions.reduce((sum, t) => sum + (parseFloat(t.amount) || 0), 0);
  const streamBreakdown = {};
  recentTransactions.forEach((t) => {
    const stream = t.orderType || 'Other';
    streamBreakdown[stream] = (streamBreakdown[stream] || 0) + (parseFloat(t.amount) || 0);
  });

  return (
    <div>
      <SectionHeader
        eyebrow='Individual SME profile'
        title={data.name}
        description='Business history, model factors, and an explainable recommendation for lending review.'
        action={
          <div className='flex items-center gap-3'>
            <span className={`rounded-2xl px-4 py-3 text-sm font-medium ${
              data.risk === 'Low' ? 'bg-emerald-400/10 text-emerald-200' :
              data.risk === 'Medium' ? 'bg-amber-400/10 text-amber-200' :
              'bg-red-400/10 text-red-200'
            }`}>{data.recommendation} • {data.risk} risk</span>
          </div>
        }
      />

      {/* Activity Cards */}
      <div className='grid gap-4 md:grid-cols-2 xl:grid-cols-4'>
        {data.activity.map((item) => (
          <div key={item.label} className='rounded-3xl border border-white/10 bg-white/5 p-5 shadow-panel'>
            <p className='text-sm text-slate-400'>{item.label}</p>
            <p className='mt-3 text-3xl font-semibold text-white'>{item.value}</p>
          </div>
        ))}
      </div>

      {/* SME Profile Info + Transaction Summary */}
      <div className='mt-6 grid gap-6 xl:grid-cols-[1fr_1fr]'>
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='flex items-center gap-2 mb-4'>
            <Building2 size={20} className='text-teal-400' />
            <h3 className='text-lg font-semibold text-white'>Business Profile</h3>
          </div>
          <div className='grid grid-cols-2 gap-3'>
            <div className='rounded-xl bg-white/5 p-3'>
              <p className='text-xs text-slate-400'>Business Name</p>
              <p className='mt-1 text-sm font-medium text-white'>{data.name}</p>
            </div>
            <div className='rounded-xl bg-white/5 p-3'>
              <p className='text-xs text-slate-400'>Sector</p>
              <p className='mt-1 text-sm font-medium text-white'>{data.sector}</p>
            </div>
            <div className='rounded-xl bg-white/5 p-3'>
              <p className='text-xs text-slate-400'>Region</p>
              <p className='mt-1 text-sm font-medium text-white'>{data.region}</p>
            </div>
            <div className='rounded-xl bg-white/5 p-3'>
              <p className='text-xs text-slate-400'>Credit Score</p>
              <p className='mt-1 text-sm font-medium text-white'>{data.score}</p>
            </div>
          </div>
        </div>

        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='flex items-center gap-2 mb-4'>
            <DollarSign size={20} className='text-blue-400' />
            <h3 className='text-lg font-semibold text-white'>Transaction Summary</h3>
          </div>
          <div className='rounded-xl bg-blue-500/10 p-4 text-center mb-4'>
            <p className='text-xs text-slate-400'>Total Transacted</p>
            <p className='text-2xl font-bold text-white mt-1'>{formatCurrency(totalTransactionAmount)}</p>
            <p className='text-xs text-slate-400 mt-1'>{recentTransactions.length} transactions</p>
          </div>
          {Object.keys(streamBreakdown).length > 0 && (
            <div className='space-y-2'>
              <p className='text-xs uppercase tracking-wider text-slate-400'>By Stream</p>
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
          )}
        </div>
      </div>

      {/* Risk Assessment + Loan Recommendation */}
      <div className='mt-6 grid gap-6 xl:grid-cols-[1fr_1fr]'>
        {/* Risk Assessment */}
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='flex items-center gap-2'>
            <AlertTriangle size={20} className={data.risk === 'Low' ? 'text-emerald-400' : data.risk === 'Medium' ? 'text-amber-400' : 'text-red-400'} />
            <h3 className='text-lg font-semibold text-white'>Risk Assessment</h3>
          </div>
          <div className='mt-4'>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${
              data.risk === 'Low' ? 'bg-emerald-400/10 text-emerald-200' :
              data.risk === 'Medium' ? 'bg-amber-400/10 text-amber-200' :
              'bg-red-400/10 text-red-200'
            }`}>{data.risk} Risk</span>
          </div>
          {riskAssess?.riskReason && (
            <p className='mt-4 text-sm text-slate-300'>{riskAssess.riskReason}</p>
          )}
          {riskAssess?.riskFactors && (
            <div className='mt-6 space-y-3'>
              {riskAssess.riskFactors.map((factor) => (
                <div key={factor.name} className='flex items-center justify-between rounded-xl bg-white/5 px-4 py-2'>
                  <span className='text-sm text-slate-300'>{factor.name}</span>
                  <div className='flex items-center gap-2'>
                    <div className='h-2 w-24 rounded-full bg-slate-700'>
                      <div
                        className={`h-2 rounded-full ${
                          factor.value >= 70 ? 'bg-emerald-400' : factor.value >= 45 ? 'bg-amber-400' : 'bg-red-400'
                        }`}
                        style={{ width: `${factor.value}%` }}
                      />
                    </div>
                    <span className='text-xs text-slate-400'>{factor.value}%</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Loan Recommendation */}
        {loanRec && (
          <div className='rounded-3xl border border-blue-400/20 bg-blue-500/10 p-6 shadow-glow'>
            <div className='flex items-center gap-2'>
              <TrendingUp size={20} className='text-blue-300' />
              <h3 className='text-lg font-semibold text-white'>Loan Recommendation</h3>
            </div>
            <div className='mt-4'>
              <p className='text-sm text-slate-400'>Recommended amount</p>
              <p className='mt-1 text-4xl font-bold text-white'>{formatCurrency(loanRec.recommendedLoan)}</p>
            </div>
            <div className='mt-4 grid grid-cols-2 gap-4'>
              <div>
                <p className='text-xs text-slate-400'>Maximum limit</p>
                <p className='mt-1 text-sm font-semibold text-white'>{formatCurrency(loanRec.maxBorrowingLimit)}</p>
              </div>
              <div>
                <p className='text-xs text-slate-400'>Confidence</p>
                <p className={`mt-1 text-sm font-semibold ${
                  loanRec.confidenceScore >= 70 ? 'text-emerald-300' :
                  loanRec.confidenceScore >= 40 ? 'text-amber-300' :
                  'text-red-300'
                }`}>{loanRec.confidenceScore?.toFixed(0)}%</p>
              </div>
            </div>
            <div className='mt-4 space-y-2'>
              <div className='flex justify-between text-xs text-slate-400'>
                <span>Median transaction</span>
                <span className='text-white'>{formatCurrency(loanRec.medianTransactionValue)}</span>
              </div>
              <div className='flex justify-between text-xs text-slate-400'>
                <span>Transaction count</span>
                <span className='text-white'>{loanRec.transactionCount}</span>
              </div>
              <div className='flex justify-between text-xs text-slate-400'>
                <span>Business turnover</span>
                <span className='text-white'>{formatCurrency(loanRec.businessTurnover)}</span>
              </div>
              <div className='flex justify-between text-xs text-slate-400'>
                <span>Revenue stability</span>
                <span className='text-white'>{loanRec.revenueStability?.toFixed(0)}%</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Loan Factors */}
      {loanRec?.factors && (
        <div className='mt-6 rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Loan Calculation Factors</h3>
          <div className='mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4'>
            {loanRec.factors.map((factor) => (
              <div key={factor.name} className='rounded-2xl border border-white/10 bg-white/5 p-4'>
                <div className='flex items-center gap-2'>
                  <CheckCircle2 size={14} className={factor.value >= 50 ? 'text-emerald-400' : 'text-amber-400'} />
                  <span className='text-sm font-medium text-white'>{factor.name}</span>
                </div>
                <p className='mt-2 text-xs text-slate-400'>{factor.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Charts */}
      <div className='mt-6 grid gap-6 xl:grid-cols-[1.2fr_0.8fr]'>
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Transaction + score timeline</h3>
          <div className='mt-6 h-80'>
            <ResponsiveContainer width='100%' height='100%'>
              <LineChart data={data.timeline}>
                <CartesianGrid stroke='rgba(148,163,184,0.14)' vertical={false} />
                <XAxis dataKey='month' tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <Tooltip />
                <Line dataKey='score' stroke='#60a5fa' strokeWidth={3} dot={{ fill: '#60a5fa', r: 4 }} />
                <Line dataKey='transactions' stroke='#a78bfa' strokeWidth={3} dot={{ fill: '#a78bfa', r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Feature importance</h3>
          <div className='mt-6 h-80'>
            <ResponsiveContainer width='100%' height='100%'>
              <BarChart data={data.factors} layout='vertical' margin={{ left: 10 }}>
                <CartesianGrid stroke='rgba(148,163,184,0.14)' horizontal={false} />
                <XAxis type='number' tick={{ fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis dataKey='factor' type='category' tick={{ fill: '#cbd5e1' }} axisLine={false} tickLine={false} width={130} />
                <Tooltip />
                <Bar dataKey='weight' fill='#3b82f6' radius={[0, 14, 14, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Transactions */}
      {recentTransactions.length > 0 && (
        <div className='mt-6 rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Recent Transactions</h3>
          <div className='mt-4 overflow-x-auto'>
            <table className='min-w-full text-left text-sm'>
              <thead className='text-slate-400'>
                <tr>
                  <th className='px-4 py-2 font-medium'>Date</th>
                  <th className='px-4 py-2 font-medium'>Counterparty</th>
                  <th className='px-4 py-2 font-medium'>Amount</th>
                  <th className='px-4 py-2 font-medium'>Status</th>
                  <th className='px-4 py-2 font-medium'>Type</th>
                </tr>
              </thead>
              <tbody>
                {recentTransactions.map((tx) => (
                  <tr key={tx.id} className='border-t border-white/5 text-slate-200'>
                    <td className='px-4 py-2'>{tx.paymentDate}</td>
                    <td className='px-4 py-2'>{tx.counterparty}</td>
                    <td className='px-4 py-2 font-medium'>{formatCurrency(tx.amount)}</td>
                    <td className='px-4 py-2'>
                      <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                        tx.paymentStatus === 'Paid' ? 'bg-emerald-400/10 text-emerald-200' :
                        tx.paymentStatus === 'Late' ? 'bg-red-400/10 text-red-200' :
                        'bg-amber-400/10 text-amber-200'
                      }`}>{tx.paymentStatus}</span>
                    </td>
                    <td className='px-4 py-2'>{tx.orderType}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* AI Explanation */}
      <div className='mt-6 rounded-3xl border border-blue-400/20 bg-blue-500/10 p-6 shadow-glow'>
        <div className='flex items-start gap-3'>
          <Info className='mt-1 text-blue-300' size={20} />
          <div>
            <p className='text-sm uppercase tracking-[0.2em] text-blue-100'>AI Recommendation</p>
            <p className='mt-4 text-sm leading-7 text-slate-100'>{data.explanation}</p>
          </div>
        </div>
      </div>

      {/* OCR Documents placeholder */}
      <div className='mt-6 rounded-3xl border border-white/10 bg-white/5 p-6 shadow-panel'>
        <h3 className='text-lg font-semibold text-white'>OCR Document Verification</h3>
        <p className='mt-2 text-sm text-slate-400'>No OCR documents available for this SME. Receipts uploaded during transaction capture will appear here for verification.</p>
      </div>
    </div>
  );
}