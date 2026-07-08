import { useState } from 'react';
import { ArrowRight, Shield } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { api } from '../lib/api';

export default function AuthPage() {
  const [isSignIn, setIsSignIn] = useState(true);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    if (!email || !password) {
      setError('Enter both email and password to continue.');
      return;
    }

    if (!isSignIn) {
      if (!fullName.trim()) {
        setError('Enter your full name to create an account.');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match.');
        return;
      }
    }

    setLoading(true);
    try {
      const response = isSignIn
        ? await api.post('/auth/login', { email, password, role: 'lender' })
        : await api.post('/auth/lender/signup', { fullName: fullName.trim(), email, password });

      login(response.data.user);
      navigate('/dashboard');
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || 'Authentication failed. Please try again.');
    } finally {
      setLoading(false);
    }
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
          <div className='mb-6 flex gap-3 rounded-2xl bg-slate-900/70 p-2 text-sm'>
            <button onClick={() => setIsSignIn(true)} className={`flex-1 rounded-2xl px-4 py-3 font-medium transition ${isSignIn ? 'bg-blue-500 text-white' : 'text-slate-300'}`}>
              Sign in
            </button>
            <button onClick={() => setIsSignIn(false)} className={`flex-1 rounded-2xl px-4 py-3 font-medium transition ${!isSignIn ? 'bg-blue-500 text-white' : 'text-slate-300'}`}>
              Create account
            </button>
          </div>
          <form onSubmit={handleSubmit} className='mt-6 space-y-4'>
            {!isSignIn && (
              <label className='block'>
                <span className='mb-2 block text-sm text-slate-300'>Full name</span>
                <input
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-blue-400'
                  placeholder='Amina Hassan'
                />
              </label>
            )}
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
            {!isSignIn && (
              <label className='block'>
                <span className='mb-2 block text-sm text-slate-300'>Confirm password</span>
                <input
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  type='password'
                  className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-blue-400'
                  placeholder='••••••••'
                />
              </label>
            )}
            <button type='submit' disabled={loading} className='inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-blue-500 to-violet-500 px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-70'>
              {loading ? 'Please wait...' : isSignIn ? 'Enter lender dashboard' : 'Create account'} <ArrowRight size={18} />
            </button>
            {error && <p className='text-sm text-red-400'>{error}</p>}
          </form>
          <p className='mt-5 text-center text-sm text-slate-400'>{isSignIn ? 'Sign in to continue to the lender dashboard.' : 'Create a lender account to access the dashboard.'}</p>
        </div>
      </div>
    </div>
  );
}
