import { useState } from 'react';
import { ArrowRight, Shield } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function AuthPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!email || !password) {
      setError('Enter both email and password to continue.');
      return;
    }
    login(email);
    navigate('/dashboard');
  };

  return (
    <div className='min-h-screen bg-grid-soft px-6 py-10'>
      <div className='mx-auto grid max-w-6xl items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]'>
        <div className='rounded-[36px] border border-white/10 bg-slate-950/75 p-10 shadow-panel'>
          <div className='inline-flex items-center gap-2 rounded-full border border-blue-400/30 bg-blue-500/10 px-4 py-2 text-sm text-blue-100'>
            <Shield size={16} /> Risk intelligence for lenders
          </div>
          <h1 className='mt-6 text-5xl font-semibold leading-tight text-white'>Approve smarter with explainable SME credit intelligence.</h1>
          <p className='mt-6 max-w-xl text-lg text-slate-300'>Monitor portfolio risk, inspect individual businesses, and make transparent financing decisions from one modern dashboard.</p>
          <div className='mt-8 flex flex-wrap gap-3 text-sm text-slate-300'>
            <span className='rounded-full border border-white/10 px-4 py-2'>KPI overview</span>
            <span className='rounded-full border border-white/10 px-4 py-2'>Risk analytics</span>
            <span className='rounded-full border border-white/10 px-4 py-2'>Explainable outputs</span>
          </div>
        </div>

        <div className='rounded-[36px] border border-white/10 bg-white/5 p-8 shadow-panel backdrop-blur'>
          <p className='text-sm uppercase tracking-[0.2em] text-slate-400'>Admin sign in</p>
          <form onSubmit={handleSubmit} className='mt-6 space-y-4'>
            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Work email</span>
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-blue-400'
                placeholder='risk.team@bank.co.tz'
                type='email'
              />
            </label>
            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Password</span>
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type='password'
                className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-blue-400'
                placeholder='••••••••'
              />
            </label>
            <button type='submit' className='inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-blue-500 to-violet-500 px-4 py-3 text-sm font-semibold text-white'>
              Enter lender dashboard <ArrowRight size={18} />
            </button>
            {error && <p className='text-sm text-red-400'>{error}</p>}
          </form>
          <p className='mt-5 text-center text-sm text-slate-400'>Demo login takes you directly into the bank dashboard.</p>
        </div>
      </div>
    </div>
  );
}
