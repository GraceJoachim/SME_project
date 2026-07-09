import { useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi, isMock } from '../lib/api';

const initialForm = {
  counterparty: '',
  amount: '',
  paymentDate: '',
  orderType: 'Distributor',
  deliveryCompleted: 'Yes',
  notes: '',
};

export default function AddTransactionPage() {
  const [form, setForm] = useState(initialForm);
  const [message, setMessage] = useState('');
  const [receiptFile, setReceiptFile] = useState(null);
  const [receiptResult, setReceiptResult] = useState(null);
  const [receiptMessage, setReceiptMessage] = useState('');
  const [validatingReceipt, setValidatingReceipt] = useState(false);
  const [forceValidate, setForceValidate] = useState(false);

  const handleChange = (event) => setForm((prev) => ({ ...prev, [event.target.name]: event.target.value }));

  const handleReceiptChange = (event) => {
    setReceiptFile(event.target.files?.[0] || null);
    setReceiptResult(null);
    setReceiptMessage('');
  };

  const handleValidateReceipt = async () => {
    if (!receiptFile) return;
    setValidatingReceipt(true);
    setReceiptMessage('Validating receipt...');

    try {
      const response = await smeApi.validateReceipt(receiptFile, {
        counterparty: form.counterparty,
        amount: form.amount ? Number(form.amount) : undefined,
        paymentDate: form.paymentDate,
      }, forceValidate);
      setReceiptResult(response.parsed ? { ...response.parsed, matches: response.matches, matchScore: response.matchScore } : null);
      setReceiptMessage(response.message || 'Receipt validated successfully');
    } catch (error) {
      setReceiptMessage('Receipt validation failed.');
    } finally {
      setValidatingReceipt(false);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const response = await smeApi.createTransaction(form);
    setMessage(response.message || 'Transaction submitted');
    setForm(initialForm);
    setReceiptFile(null);
    setReceiptResult(null);
    setReceiptMessage('');
  };

  return (
    <div>
      {isMock() ? (
        <div className='mb-4 rounded-lg bg-yellow-500/10 border border-yellow-600/30 p-3 text-sm text-yellow-200'>
          Mock mode is enabled — receipt validation returns placeholder results. Set `VITE_USE_MOCK_DATA=false` in the SME frontend `.env` and restart the dev server to test real OCR.
        </div>
      ) : null}
      <SectionHeader
        eyebrow='Capture new business activity'
        title='Add a transaction'
        description='Use this form to send clean structured data into your backend and ML scoring pipeline.'
      />

      <div className='grid gap-6 xl:grid-cols-[1.15fr_0.85fr]'>
        <form onSubmit={handleSubmit} className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
          <div className='grid gap-4 md:grid-cols-2'>
            {[
              ['counterparty', 'Customer / buyer name', 'e.g. Kariakoo Retailers'],
              ['amount', 'Transaction amount (TZS)', 'e.g. 2400000'],
              ['paymentDate', 'Expected payment date', ''],
            ].map(([name, label, placeholder]) => (
              <label key={name} className='block'>
                <span className='mb-2 block text-sm text-slate-300'>{label}</span>
                <input
                  name={name}
                  value={form[name]}
                  onChange={handleChange}
                  placeholder={placeholder}
                  type={name === 'paymentDate' ? 'date' : 'text'}
                  className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400'
                />
              </label>
            ))}

            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Customer type</span>
              <select name='orderType' value={form.orderType} onChange={handleChange} className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400'>
                <option className='bg-slate-950'>Distributor</option>
                <option className='bg-slate-950'>Supplier</option>
                <option className='bg-slate-950'>Retailer</option>
              </select>
            </label>

            <label className='block'>
              <span className='mb-2 block text-sm text-slate-300'>Delivery completed?</span>
              <select name='deliveryCompleted' value={form.deliveryCompleted} onChange={handleChange} className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400'>
                <option className='bg-slate-950'>Yes</option>
                <option className='bg-slate-950'>No</option>
              </select>
            </label>
          </div>

          <label className='mt-4 block'>
            <span className='mb-2 block text-sm text-slate-300'>Notes</span>
            <textarea name='notes' value={form.notes} onChange={handleChange} rows='5' className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400' placeholder='Delivery notes, unusual delays, customer comments...' />
          </label>

          <label className='mt-4 block'>
            <span className='mb-2 block text-sm text-slate-300'>Upload receipt proof (optional)</span>
            <input
              type='file'
              accept='image/*,.pdf'
              onChange={handleReceiptChange}
              className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400'
            />
          </label>

          <div className='mt-3 flex flex-col gap-3 sm:flex-row sm:items-center'>
            <button
              type='button'
              onClick={handleValidateReceipt}
              disabled={!receiptFile || validatingReceipt || (isMock() && !forceValidate)}
              className='inline-flex items-center justify-center rounded-2xl bg-slate-800 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50'
            >
              {validatingReceipt ? 'Validating...' : 'Validate receipt'}
            </button>
            <label className='flex items-center gap-2'>
              <input type='checkbox' checked={forceValidate} onChange={(e) => setForceValidate(e.target.checked)} className='h-4 w-4' />
              <span className='text-sm text-slate-300'>Force validate (bypass frontend mock)</span>
            </label>
            <button
              type='submit'
              className='inline-flex items-center justify-center rounded-2xl bg-gradient-to-r from-teal-500 to-cyan-400 px-5 py-3 text-sm font-semibold text-slate-950'
            >
              Save transaction
            </button>
          </div>

          {receiptMessage ? (
            <div className='mt-4 rounded-2xl border border-slate-600/70 bg-slate-900/80 px-4 py-3 text-sm text-slate-200'>
              {receiptMessage}
            </div>
          ) : null}

          {receiptResult ? (
            <div className='mt-4 rounded-2xl border border-teal-400/20 bg-teal-400/10 p-4 text-sm text-teal-100'>
              <p className='font-semibold text-white'>Parsed receipt preview</p>
              <p className='mt-2'>Counterparty: {receiptResult.counterparty}</p>
              <p>Amount: {receiptResult.amount}</p>
              <p>Payment date: {receiptResult.paymentDate}</p>
              {receiptResult.matchScore != null ? (
                <p className='mt-2 font-semibold'>Match score: {receiptResult.matchScore}%</p>
              ) : null}
              {receiptResult.matches ? (
                <div className='mt-2 text-sm'>
                  <p>Amount match: {receiptResult.matches.amount ? 'Yes' : 'No'}</p>
                  <p>Date match: {receiptResult.matches.paymentDate ? 'Yes' : 'No'}</p>
                  <p>Counterparty match: {receiptResult.matches.counterparty ? 'Yes' : 'No'}</p>
                </div>
              ) : null}
            </div>
          ) : null}

          {message ? (
            <div className='mt-5 inline-flex items-center gap-2 rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-3 text-sm text-emerald-200'>
              <CheckCircle2 size={16} /> {message}
            </div>
          ) : null}
        </form>

        <div className='rounded-3xl border border-white/10 bg-white/5 p-6 shadow-panel'>
          <h3 className='text-lg font-semibold text-white'>Transaction capture</h3>
          <p className='mt-4 text-sm text-slate-300'>
            Enter the transaction details that matter for credit scoring: amount, payment date, customer type, and delivery completion.
          </p>
          <p className='mt-4 text-sm text-slate-300'>
            Use optional receipt upload to verify transactions with OCR-backed proof of payment and speed lender review.
          </p>
        </div>
      </div>
    </div>
  );
}
