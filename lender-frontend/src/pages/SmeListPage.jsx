import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import SectionHeader from '../components/SectionHeader';
import { lenderApi } from '../lib/api';

function formatCurrency(value) {
  if (!value) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

export default function SmeListPage() {
  const [items, setItems] = useState([]);
  const [riskFilter, setRiskFilter] = useState('All');
  const [search, setSearch] = useState('');

  useEffect(() => {
    lenderApi.getSmes().then(setItems);
  }, []);

  const filtered = useMemo(() => {
    return items.filter((item) => {
      const riskMatch = riskFilter === 'All' || item.risk === riskFilter;
      const searchMatch = item.name.toLowerCase().includes(search.toLowerCase()) || item.region.toLowerCase().includes(search.toLowerCase());
      return riskMatch && searchMatch;
    });
  }, [items, riskFilter, search]);

  return (
    <div>
      <SectionHeader
        eyebrow='SME decision table'
        title='Browse, filter, and inspect businesses'
        description='Each SME shows risk category, recommended loan amount, and confidence score as separate outputs.'
        action={
          <div className='flex flex-wrap gap-3'>
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder='Search SME or region'
              className='rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition focus:border-blue-400'
            />
            <select value={riskFilter} onChange={(event) => setRiskFilter(event.target.value)} className='rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition focus:border-blue-400'>
              {['All', 'Low', 'Medium', 'High'].map((item) => <option key={item} className='bg-slate-950'>{item}</option>)}
            </select>
          </div>
        }
      />

      {/* SME Cards with Risk + Loan + Confidence */}
      <div className='grid gap-4 md:grid-cols-2 xl:grid-cols-3'>
        {filtered.map((item) => (
          <Link
            key={item.id}
            to={`/smes/${item.id}`}
            className='rounded-3xl border border-white/10 bg-slate-900/75 p-5 shadow-panel transition-all duration-200 hover:border-blue-400/20 hover:bg-slate-900 hover:shadow-glow'
          >
            <div className='flex items-start justify-between'>
              <div>
                <h3 className='text-lg font-semibold text-white'>{item.name}</h3>
                <p className='mt-1 text-sm text-slate-400'>{item.region} • {item.sector}</p>
              </div>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${
                item.risk === 'Low' ? 'bg-emerald-400/10 text-emerald-200' :
                item.risk === 'Medium' ? 'bg-amber-400/10 text-amber-200' :
                'bg-red-400/10 text-red-200'
              }`}>{item.risk}</span>
            </div>

            {item.recommendedLoan != null && (
              <div className='mt-4 grid grid-cols-2 gap-3 rounded-2xl bg-white/5 p-3'>
                <div>
                  <p className='text-xs text-slate-500'>Recommended Loan</p>
                  <p className='mt-1 text-sm font-semibold text-white'>{formatCurrency(item.recommendedLoan)}</p>
                </div>
                <div>
                  <p className='text-xs text-slate-500'>Confidence</p>
                  <p className={`mt-1 text-sm font-semibold ${
                    (item.confidence || 0) >= 70 ? 'text-emerald-300' :
                    (item.confidence || 0) >= 40 ? 'text-amber-300' :
                    'text-red-300'
                  }`}>{item.confidence?.toFixed(0) || '0'}%</p>
                </div>
              </div>
            )}

            <div className='mt-3 flex items-center justify-between text-xs text-slate-500'>
              <span>Score: {item.score}</span>
              <span>Default: {item.defaultProbability}</span>
            </div>

            {item.medianTransaction && (
              <p className='mt-2 text-xs text-slate-500'>
                Median tx: {formatCurrency(item.medianTransaction)} • {item.transactionCount || 0} transactions
              </p>
            )}
          </Link>
        ))}
      </div>
    </div>
  );
}