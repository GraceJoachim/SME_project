import { useState } from 'react';
import { ArrowRight, ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { api } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';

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
      setError('Please enter email and password.');
      return;
    }

    if (!isSignIn) {
      if (!fullName.trim()) {
        setError('Please enter your name.');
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
        ? await api.post('/auth/login', { email, password, role: 'sme' })
        : await api.post('/auth/signup', {
          fullName: fullName.trim(),
          email,
          password,
          businessName: fullName.trim(),
          businessType: 'General',
          yearsInBusiness: 0,
        });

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
          <div className='inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/10 px-4 py-2 text-sm text-teal-100'>
            <ShieldCheck size={16} /> AI-powered SME financing
          </div>
          <h1 className='mt-6 text-5xl font-semibold leading-tight text-white'>Turn your business activity into loan-ready trust.</h1>
          <p className='mt-6 max-w-xl text-lg text-slate-300'>Track your transactions, understand your score, and get lender-ready recommendations from your credit intelligence dashboard.</p>
          <div className='mt-8 flex flex-wrap gap-3 text-sm text-slate-300'>
            <span className='rounded-full border border-white/10 px-4 py-2'>Credit score insights</span>
            <span className='rounded-full border border-white/10 px-4 py-2'>Loan readiness guidance</span>
            <span className='rounded-full border border-white/10 px-4 py-2'>Model-friendly API design</span>
          </div>
        </div>

        <div className='rounded-[36px] border border-white/10 bg-white/5 p-8 shadow-panel backdrop-blur'>
          <div className='mb-6 flex gap-3 rounded-2xl bg-slate-900/70 p-2 text-sm'>
            <button onClick={() => setIsSignIn(true)} className={`flex-1 rounded-2xl px-4 py-3 font-medium transition ${isSignIn ? 'bg-teal-500 text-white' : 'text-slate-300'}`}>
              Sign in
            </button>
            <button onClick={() => setIsSignIn(false)} className={`flex-1 rounded-2xl px-4 py-3 font-medium transition ${!isSignIn ? 'bg-teal-500 text-white' : 'text-slate-300'}`}>
              Create account
            </button>
          </div>
          <form onSubmit={handleSubmit} className='space-y-4'>
            {!isSignIn && (
              <label className='block'>
                <span className='mb-2 block text-sm text-slate-300'>Full name</span>
                <input
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none ring-0 transition focus:border-teal-400'
                  placeholder='Amina Traders'
                />
              </label>
            )}
            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Email address</span>
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none ring-0 transition focus:border-teal-400'
                placeholder='you@business.co.tz'
                type='email'
              />
            </label>
            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Password</span>
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type='password'
                className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-teal-400'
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
                  className='w-full rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-3 text-white outline-none transition focus:border-teal-400'
                  placeholder='••••••••'
                />
              </label>
            )}
            <button type='submit' disabled={loading} className='inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-teal-500 to-cyan-400 px-4 py-3 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-70'>
              {loading ? 'Please wait...' : isSignIn ? 'Continue to dashboard' : 'Create account'} <ArrowRight size={18} />
            </button>
            {error && <p className='text-sm text-red-400'>{error}</p>}
          </form>
          <p className='mt-5 text-center text-sm text-slate-400'>
            {isSignIn ? 'Demo login takes you directly into the SME dashboard.' : 'Create your account to get started with SME financing.'}
          </p>
        </div>
      </div>
    </div>
  );
}
