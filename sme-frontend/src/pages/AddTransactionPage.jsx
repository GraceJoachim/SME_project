import { useState, useRef } from 'react';
import { CheckCircle2, Upload, FileText, AlertCircle, Camera, Loader2 } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

const initialForm = {
  counterparty: '',
  amount: '',
  paymentDate: '',
  orderType: 'Distributor',
  deliveryCompleted: 'Yes',
  notes: '',
};

export default function AddTransactionPage() {
  const [step, setStep] = useState('upload'); // 'upload' | 'form' | 'submitted'
  const [form, setForm] = useState(initialForm);
  const [message, setMessage] = useState('');
  const [receiptFile, setReceiptFile] = useState(null);
  const [receiptPreview, setReceiptPreview] = useState(null);
  const [receiptResult, setReceiptResult] = useState(null);
  const [receiptMessage, setReceiptMessage] = useState('');
  const [validatingReceipt, setValidatingReceipt] = useState(false);
  const [ocrError, setOcrError] = useState(false);
  const [ocrMissingFields, setOcrMissingFields] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const fileInputRef = useRef(null);

  const handleChange = (event) => setForm((prev) => ({ ...prev, [event.target.name]: event.target.value }));

  const handleFileSelect = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setReceiptFile(file);
    setReceiptResult(null);
    setReceiptMessage('');
    setOcrError(false);
    setOcrMissingFields([]);

    // Create preview URL
    const previewUrl = URL.createObjectURL(file);
    setReceiptPreview(previewUrl);

    // Auto-trigger OCR validation
    setValidatingReceipt(true);
    setReceiptMessage('Scanning receipt...');

    try {
      const response = await smeApi.validateReceipt(file, {});
      const parsed = response.parsed;

      if (!response.ok) {
        setOcrError(true);
        setReceiptMessage(response.message || 'Could not read receipt. Please try a clearer image.');
        setValidatingReceipt(false);
        return;
      }

      setReceiptResult(parsed);
      setReceiptMessage(response.message || 'Receipt scanned successfully');

      // Auto-fill form fields from OCR parsed data
      const filledForm = { ...initialForm };
      const missing = [];

      if (parsed.counterparty) {
        filledForm.counterparty = parsed.counterparty;
      } else {
        missing.push('counterparty');
      }

      if (parsed.amount) {
        filledForm.amount = String(parsed.amount);
      } else {
        missing.push('amount');
      }

      if (parsed.paymentDate) {
        filledForm.paymentDate = parsed.paymentDate;
      } else {
        missing.push('paymentDate');
      }

      setForm(filledForm);
      setOcrMissingFields(missing);

      // Move to form step
      setStep('form');
    } catch (error) {
      setOcrError(true);
      setReceiptMessage('Receipt validation failed. Please try uploading a clearer image.');
    } finally {
      setValidatingReceipt(false);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      const response = await smeApi.createTransaction(form);
      setMessage(response.message || 'Transaction submitted successfully');
      setStep('submitted');
      setForm(initialForm);
      setReceiptFile(null);
      setReceiptPreview(null);
      setReceiptResult(null);
      setReceiptMessage('');
      setOcrMissingFields([]);
    } catch (err) {
      setMessage('Failed to save transaction. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setStep('upload');
    setForm(initialForm);
    setReceiptFile(null);
    setReceiptPreview(null);
    setReceiptResult(null);
    setReceiptMessage('');
    setOcrError(false);
    setOcrMissingFields([]);
    setMessage('');
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return (
    <div>
      <SectionHeader
        eyebrow='Capture new business activity'
        title='Add a transaction'
        description='Upload a receipt image to automatically extract transaction details using OCR.'
      />

      {step === 'submitted' ? (
        <div className='rounded-3xl border border-emerald-400/20 bg-emerald-400/10 p-8 text-center'>
          <CheckCircle2 size={48} className='mx-auto text-emerald-400' />
          <h3 className='mt-4 text-xl font-semibold text-white'>Transaction Saved</h3>
          <p className='mt-2 text-sm text-slate-300'>{message}</p>
          <button
            onClick={handleReset}
            className='mt-6 inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-teal-500 to-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950'
          >
            <Upload size={16} /> Add another transaction
          </button>
        </div>
      ) : step === 'upload' ? (
        <div className='grid gap-6 xl:grid-cols-1 max-w-2xl mx-auto'>
          <div
            onClick={() => fileInputRef.current?.click()}
            className='cursor-pointer rounded-3xl border-2 border-dashed border-teal-400/40 bg-slate-900/50 p-12 text-center transition hover:border-teal-400 hover:bg-slate-900/80'
          >
            <Camera size={48} className='mx-auto text-teal-400' />
            <h3 className='mt-4 text-lg font-semibold text-white'>Upload Receipt Image</h3>
            <p className='mt-2 text-sm text-slate-400'>
              Take a photo or upload a receipt image. OCR will extract the transaction details automatically.
            </p>
            <p className='mt-1 text-xs text-slate-500'>Supported: PNG, JPG, JPEG, PDF</p>
            <input
              ref={fileInputRef}
              type='file'
              accept='image/*,.pdf'
              onChange={handleFileSelect}
              className='hidden'
            />
            {validatingReceipt && (
              <div className='mt-4 flex items-center justify-center gap-2 text-teal-400'>
                <Loader2 size={20} className='animate-spin' />
                <span>Scanning receipt...</span>
              </div>
            )}
          </div>

          {receiptMessage && !validatingReceipt ? (
            <div className={`rounded-2xl border px-4 py-3 text-sm ${
              ocrError
                ? 'border-red-400/20 bg-red-400/10 text-red-200'
                : 'border-teal-400/20 bg-teal-400/10 text-teal-100'
            }`}>
              <div className='flex items-start gap-3'>
                <AlertCircle size={18} className='mt-0.5 flex-shrink-0' />
                <div>
                  <p>{receiptMessage}</p>
                  {ocrError && (
                    <button
                      onClick={() => fileInputRef.current?.click()}
                      className='mt-2 text-sm font-medium underline hover:text-white'
                    >
                      Try uploading a different image
                    </button>
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </div>
      ) : (
        /* Form step - OCR data loaded */
        <div className='grid gap-6 xl:grid-cols-[1.15fr_0.85fr]'>
          <form onSubmit={handleSubmit} className='rounded-3xl border border-white/10 bg-slate-900/75 p-6 shadow-panel'>
            {/* Receipt preview */}
            {receiptPreview && (
              <div className='mb-6 overflow-hidden rounded-2xl border border-white/10'>
                <img src={receiptPreview} alt='Receipt preview' className='max-h-48 w-full object-contain bg-slate-800' />
              </div>
            )}

            {receiptResult && ocrMissingFields.length > 0 && (
              <div className='mb-6 rounded-2xl border border-amber-400/20 bg-amber-400/10 p-4 text-sm text-amber-200'>
                <div className='flex items-start gap-2'>
                  <AlertCircle size={18} className='mt-0.5 flex-shrink-0' />
                  <div>
                    <p className='font-semibold'>Some fields could not be read from the receipt</p>
                    <p className='mt-1'>Please fill in the missing information manually:</p>
                    <ul className='mt-2 list-inside list-disc space-y-1'>
                      {ocrMissingFields.map((field) => (
                        <li key={field} className='capitalize'>{field.replace(/([A-Z])/g, ' $1').trim()}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            )}

            <div className='grid gap-4 md:grid-cols-2'>
              {[
                ['counterparty', 'Customer / buyer name', 'e.g. Kariakoo Retailers'],
                ['amount', 'Transaction amount (TZS)', 'e.g. 2400000'],
                ['paymentDate', 'Payment date', ''],
              ].map(([name, label, placeholder]) => {
                const isMissing = ocrMissingFields.includes(name);
                return (
                  <label key={name} className={`block ${isMissing ? 'ring-2 ring-amber-400/50 rounded-2xl p-1' : ''}`}>
                    <span className='mb-2 block text-sm text-slate-300'>
                      {label}
                      {isMissing && <span className='ml-2 text-xs text-amber-400'>(missing from receipt)</span>}
                    </span>
                    <input
                      name={name}
                      value={form[name]}
                      onChange={handleChange}
                      placeholder={placeholder}
                      type={name === 'paymentDate' ? 'date' : 'text'}
                      required
                      className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400'
                    />
                  </label>
                );
              })}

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
              <textarea name='notes' value={form.notes} onChange={handleChange} rows='4' className='w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-teal-400' placeholder='Delivery notes, unusual delays, customer comments...' />
            </label>

            <div className='mt-6 flex flex-wrap items-center justify-between gap-3'>
              <button
                type='button'
                onClick={handleReset}
                className='rounded-2xl bg-slate-800 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-700'
              >
                Start over with new receipt
              </button>
              <button
                type='submit'
                disabled={submitting}
                className='inline-flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-teal-500 to-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 disabled:opacity-50'
              >
                {submitting ? (
                  <>
                    <Loader2 size={16} className='animate-spin' /> Saving...
                  </>
                ) : (
                  <>
                    <CheckCircle2 size={16} /> Save transaction
                  </>
                )}
              </button>
            </div>

            {message && step === 'form' ? (
              <div className='mt-4 inline-flex items-center gap-2 rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-3 text-sm text-emerald-200'>
                <CheckCircle2 size={16} /> {message}
              </div>
            ) : null}
          </form>

          <div className='rounded-3xl border border-white/10 bg-white/5 p-6 shadow-panel'>
            <h3 className='text-lg font-semibold text-white'>OCR Receipt Scanning</h3>
            <div className='mt-4 space-y-4'>
              <div className='flex items-start gap-3'>
                <Upload className='mt-1 text-teal-400' size={18} />
                <div>
                  <p className='text-sm font-medium text-white'>1. Upload receipt</p>
                  <p className='mt-1 text-xs text-slate-400'>Take a photo or upload a receipt image</p>
                </div>
              </div>
              <div className='flex items-start gap-3'>
                <FileText className='mt-1 text-teal-400' size={18} />
                <div>
                  <p className='text-sm font-medium text-white'>2. OCR extracts data</p>
                  <p className='mt-1 text-xs text-slate-400'>Amount, date, and customer name are read automatically</p>
                </div>
              </div>
              <div className='flex items-start gap-3'>
                <CheckCircle2 className='mt-1 text-teal-400' size={18} />
                <div>
                  <p className='text-sm font-medium text-white'>3. Fill missing info</p>
                  <p className='mt-1 text-xs text-slate-400'>Complete any fields OCR couldn't read, then submit</p>
                </div>
              </div>
            </div>
            {receiptResult && (
              <div className='mt-6 rounded-2xl border border-teal-400/20 bg-teal-400/10 p-4 text-sm'>
                <p className='font-semibold text-white'>Extracted data</p>
                <div className='mt-2 space-y-1 text-teal-100'>
                  <p>Counterparty: {receiptResult.counterparty || <span className='text-amber-300'>Not found</span>}</p>
                  <p>Amount: {receiptResult.amount ? `TZS ${receiptResult.amount.toLocaleString()}` : <span className='text-amber-300'>Not found</span>}</p>
                  <p>Date: {receiptResult.paymentDate || <span className='text-amber-300'>Not found</span>}</p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}