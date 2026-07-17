import { useEffect, useState, useMemo } from 'react';
import { Edit3, Trash2, Search, ArrowUpDown, Download, FileText, Eye, X, CheckCircle2, AlertCircle, Shield, AlertTriangle } from 'lucide-react';
import SectionHeader from '../components/SectionHeader';
import { smeApi } from '../lib/api';

function formatCurrency(value) {
  if (!value) return 'TZS 0';
  if (value >= 1_000_000) return `TZS ${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `TZS ${(value / 1_000).toFixed(0)}K`;
  return `TZS ${value.toLocaleString()}`;
}

function EditTransactionModal({ transaction, onClose, onSave }) {
  const [form, setForm] = useState({
    counterparty: transaction?.counterparty || '',
    amount: transaction?.amount || '',
    paymentDate: transaction?.paymentDate || '',
    paymentStatus: transaction?.paymentStatus || 'Paid',
    orderType: transaction?.orderType || 'Distributor',
    deliveryCompleted: transaction?.deliveryCompleted || 'Yes',
    notes: transaction?.notes || '',
    receiptNumber: transaction?.receiptNumber || '',
  });

  const handleChange = (e) => setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    await onSave(transaction.id, { ...form, amount: parseFloat(form.amount) || 0 });
    onClose();
  };

  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm'>
      <div className='mx-4 w-full max-w-lg rounded-3xl border border-white/10 bg-slate-900 p-6 shadow-2xl'>
        <div className='flex items-center justify-between'>
          <h3 className='text-lg font-semibold text-white'>Edit Transaction</h3>
          <button onClick={onClose} className='rounded-full p-1 text-slate-400 hover:bg-white/5 hover:text-white'>
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className='mt-6 space-y-4'>
          <div className='grid grid-cols-2 gap-4'>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Counterparty</span>
              <input name='counterparty' value={form.counterparty} onChange={handleChange} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400' />
            </label>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Amount (TZS)</span>
              <input name='amount' value={form.amount} onChange={handleChange} type='number' className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400' />
            </label>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Payment Date</span>
              <input name='paymentDate' value={form.paymentDate} onChange={handleChange} type='date' className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400' />
            </label>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Status</span>
              <select name='paymentStatus' value={form.paymentStatus} onChange={handleChange} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400'>
                <option className='bg-slate-950'>Paid</option>
                <option className='bg-slate-950'>Late</option>
                <option className='bg-slate-950'>Pending</option>
                <option className='bg-slate-950'>Defaulted</option>
              </select>
            </label>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Type</span>
              <select name='orderType' value={form.orderType} onChange={handleChange} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400'>
                <option className='bg-slate-950'>Distributor</option>
                <option className='bg-slate-950'>Supplier</option>
                <option className='bg-slate-950'>Retailer</option>
              </select>
            </label>
            <label className='block'>
              <span className='mb-1 block text-xs text-slate-400'>Delivery</span>
              <select name='deliveryCompleted' value={form.deliveryCompleted} onChange={handleChange} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400'>
                <option className='bg-slate-950'>Yes</option>
                <option className='bg-slate-950'>No</option>
              </select>
            </label>
          </div>

          <label className='block'>
            <span className='mb-1 block text-xs text-slate-400'>Receipt Number</span>
            <input name='receiptNumber' value={form.receiptNumber} onChange={handleChange} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400' />
          </label>

          <label className='block'>
            <span className='mb-1 block text-xs text-slate-400'>Notes</span>
            <textarea name='notes' value={form.notes} onChange={handleChange} rows={3} className='w-full rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-teal-400' />
          </label>

          <div className='flex justify-end gap-3 pt-2'>
            <button type='button' onClick={onClose} className='rounded-xl bg-slate-800 px-5 py-2 text-sm text-white hover:bg-slate-700'>Cancel</button>
            <button type='submit' className='rounded-xl bg-teal-500 px-5 py-2 text-sm font-semibold text-slate-950 hover:bg-teal-400'>Save changes</button>
          </div>
        </form>
      </div>
    </div>
  );
}

function DeleteConfirmModal({ transaction, onClose, onDelete }) {
  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm'>
      <div className='mx-4 w-full max-w-md rounded-3xl border border-white/10 bg-slate-900 p-6 shadow-2xl'>
        <div className='flex items-center gap-3'>
          <AlertCircle className='text-red-400' size={24} />
          <h3 className='text-lg font-semibold text-white'>Delete Transaction</h3>
        </div>
        <p className='mt-4 text-sm text-slate-300'>
          Are you sure you want to delete this transaction with <strong>{transaction?.counterparty}</strong> for <strong>{formatCurrency(transaction?.amount)}</strong>? This action cannot be undone.
        </p>
        <div className='mt-6 flex justify-end gap-3'>
          <button onClick={onClose} className='rounded-xl bg-slate-800 px-5 py-2 text-sm text-white hover:bg-slate-700'>Cancel</button>
          <button onClick={() => { onDelete(transaction.id); onClose(); }} className='rounded-xl bg-red-500 px-5 py-2 text-sm font-semibold text-white hover:bg-red-400'>Delete</button>
        </div>
      </div>
    </div>
  );
}

function FraudAlertBadge({ transactionId, fraudData }) {
  if (!fraudData || !fraudData.is_suspicious) return null;
  
  return (
    <div className='rounded-xl border border-red-400/20 bg-red-400/10 p-3 mb-4'>
      <div className='flex items-start gap-2'>
        <AlertTriangle className='text-red-400 mt-0.5 flex-shrink-0' size={16} />
        <div>
          <p className='text-sm font-medium text-red-200'>Fraud Alert</p>
          <p className='text-xs text-red-300 mt-1'>{fraudData.summary}</p>
          {fraudData.reasons && fraudData.reasons.length > 0 && (
            <ul className='mt-1 text-xs text-red-400 list-disc list-inside'>
              {fraudData.reasons.slice(0, 2).map((reason, idx) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

export default function TransactionManagementPage() {
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('date');
  const [sortOrder, setSortOrder] = useState('desc');
  const [statusFilter, setStatusFilter] = useState('All');
  const [editingTransaction, setEditingTransaction] = useState(null);
  const [deletingTransaction, setDeletingTransaction] = useState(null);
  const [message, setMessage] = useState('');
  const [fraudAlerts, setFraudAlerts] = useState({});

  const loadTransactions = async () => {
    setLoading(true);
    try {
      const data = await smeApi.getTransactions();
      setTransactions(Array.isArray(data) ? data : []);
      
      // Load fraud detection for recent transactions
      if (data && data.length > 0) {
        const alerts = {};
        for (const tx of data.slice(0, 5)) {
          try {
            const fraudData = await smeApi.getFraudCheck(tx.id);
            if (fraudData && fraudData.is_suspicious) {
              alerts[tx.id] = fraudData;
            }
          } catch (err) {
            // Silently fail fraud checks
          }
        }
        setFraudAlerts(alerts);
      }
    } catch (err) {
      console.error('Failed to load transactions', err);
      setTransactions([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadTransactions(); }, []);

  const handleUpdate = async (id, payload) => {
    try {
      await smeApi.updateTransaction(id, payload);
      setMessage('Transaction updated successfully.');
      loadTransactions();
      setTimeout(() => setMessage(''), 3000);
    } catch (err) {
      setMessage('Failed to update transaction.');
    }
  };

  const handleDelete = async (id) => {
    try {
      await smeApi.deleteTransaction(id);
      setMessage('Transaction deleted successfully.');
      loadTransactions();
      setTimeout(() => setMessage(''), 3000);
    } catch (err) {
      setMessage('Failed to delete transaction.');
    }
  };

  const handleSort = (field) => {
    if (sortBy === field) {
      setSortOrder((prev) => prev === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(field);
      setSortOrder('desc');
    }
  };

  const filtered = useMemo(() => {
    let result = [...transactions];

    // Search
    if (search) {
      const lower = search.toLowerCase();
      result = result.filter((t) =>
        t.counterparty?.toLowerCase().includes(lower) ||
        String(t.amount).includes(lower) ||
        (t.receiptNumber || '').toLowerCase().includes(lower) ||
        t.paymentStatus?.toLowerCase().includes(lower)
      );
    }

    // Status filter
    if (statusFilter !== 'All') {
      result = result.filter((t) => t.paymentStatus === statusFilter);
    }

    // Sort
    result.sort((a, b) => {
      let cmp = 0;
      if (sortBy === 'amount') cmp = (a.amount || 0) - (b.amount || 0);
      else if (sortBy === 'date') cmp = (a.paymentDate || '').localeCompare(b.paymentDate || '');
      else if (sortBy === 'status') cmp = (a.paymentStatus || '').localeCompare(b.paymentStatus || '');
      else cmp = (a.counterparty || '').localeCompare(b.counterparty || '');
      return sortOrder === 'asc' ? cmp : -cmp;
    });

    return result;
  }, [transactions, search, sortBy, sortOrder, statusFilter]);

  const downloadCSV = () => {
    const headers = ['Date', 'Amount', 'Counterparty', 'Status', 'Type', 'Delivery', 'Receipt Number'];
    const rows = filtered.map((t) => [
      t.paymentDate || '',
      t.amount || 0,
      t.counterparty || '',
      t.paymentStatus || '',
      t.orderType || '',
      t.deliveryCompleted || '',
      t.receiptNumber || '',
    ]);

    const csv = [headers, ...rows].map((row) => row.join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'transactions.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const SortIcon = ({ field }) => {
    if (sortBy !== field) return <ArrowUpDown size={14} className='ml-1 opacity-30' />;
    return <ArrowUpDown size={14} className={`ml-1 ${sortOrder === 'asc' ? 'rotate-180' : ''} text-teal-400`} />;
  };

  return (
    <div>
      <SectionHeader
        eyebrow='Transaction Management'
        title='View, search, edit, and manage your transactions'
        description='Full control over your transaction history with search, sort, filter, edit, and delete capabilities.'
        action={
          <button onClick={downloadCSV} className='inline-flex items-center gap-2 rounded-2xl bg-teal-500/10 px-4 py-3 text-sm font-medium text-teal-200 hover:bg-teal-500/20'>
            <Download size={16} /> Download CSV
          </button>
        }
      />

      {message && (
        <div className='mb-4 inline-flex items-center gap-2 rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm text-emerald-200'>
          <CheckCircle2 size={16} /> {message}
        </div>
      )}

      {/* Search and Filters */}
      <div className='mb-6 flex flex-wrap gap-3'>
        <div className='relative flex-1 min-w-[200px]'>
          <Search size={16} className='absolute left-3 top-1/2 -translate-y-1/2 text-slate-400' />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder='Search counterparty, amount, receipt...'
            className='w-full rounded-2xl border border-white/10 bg-white/5 px-10 py-3 text-sm text-white outline-none transition focus:border-teal-400'
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className='rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white outline-none transition focus:border-teal-400'
        >
          <option className='bg-slate-950'>All</option>
          <option className='bg-slate-950'>Paid</option>
          <option className='bg-slate-950'>Late</option>
          <option className='bg-slate-950'>Pending</option>
          <option className='bg-slate-950'>Defaulted</option>
        </select>
      </div>

      {/* Transactions Table */}
      {loading ? (
        <div className='text-slate-300'>Loading transactions...</div>
      ) : filtered.length === 0 ? (
        <div className='rounded-3xl border border-white/10 bg-slate-900/50 p-12 text-center'>
          <FileText size={48} className='mx-auto text-slate-600' />
          <p className='mt-4 text-slate-400'>No transactions found.</p>
          <p className='mt-1 text-sm text-slate-500'>Add a transaction to get started or adjust your search filters.</p>
        </div>
      ) : (
        <div className='overflow-hidden rounded-3xl border border-white/10 bg-slate-900/75 shadow-panel'>
          <div className='overflow-x-auto'>
            <table className='min-w-full text-left text-sm'>
              <thead className='bg-white/5 text-slate-300'>
                <tr>
                  <th className='px-5 py-4 font-medium cursor-pointer hover:text-white' onClick={() => handleSort('date')}>
                    Date <SortIcon field='date' />
                  </th>
                  <th className='px-5 py-4 font-medium cursor-pointer hover:text-white' onClick={() => handleSort('amount')}>
                    Amount <SortIcon field='amount' />
                  </th>
                  <th className='px-5 py-4 font-medium cursor-pointer hover:text-white' onClick={() => handleSort('counterparty')}>
                    Counterparty <SortIcon field='counterparty' />
                  </th>
                  <th className='px-5 py-4 font-medium cursor-pointer hover:text-white' onClick={() => handleSort('status')}>
                    Status <SortIcon field='status' />
                  </th>
                  <th className='px-5 py-4 font-medium'>Type</th>
                  <th className='px-5 py-4 font-medium'>Receipt #</th>
                  <th className='px-5 py-4 font-medium'>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((t) => (
                  <tr key={t.id} className='border-t border-white/5 text-slate-200 hover:bg-white/5'>
                    <td className='px-5 py-4 whitespace-nowrap'>{t.paymentDate || '-'}</td>
                    <td className='px-5 py-4 font-medium text-white'>{formatCurrency(t.amount)}</td>
                    <td className='px-5 py-4'>{t.counterparty}</td>
                    <td className='px-5 py-4'>
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        t.paymentStatus === 'Paid' ? 'bg-emerald-400/10 text-emerald-200' :
                        t.paymentStatus === 'Late' ? 'bg-red-400/10 text-red-200' :
                        t.paymentStatus === 'Pending' ? 'bg-amber-400/10 text-amber-200' :
                        'bg-slate-400/10 text-slate-200'
                      }`}>{t.paymentStatus}</span>
                    </td>
                    <td className='px-5 py-4'>{t.orderType}</td>
                    <td className='px-5 py-4 text-slate-400 text-xs'>{t.receiptNumber || '-'}</td>
                    <td className='px-5 py-4'>
                      <div className='flex items-center gap-2'>
                        <button
                          onClick={() => setEditingTransaction(t)}
                          className='rounded-xl bg-blue-500/10 p-2 text-blue-300 hover:bg-blue-500/20'
                          title='Edit'
                        >
                          <Edit3 size={14} />
                        </button>
                        <button
                          onClick={() => setDeletingTransaction(t)}
                          className='rounded-xl bg-red-500/10 p-2 text-red-300 hover:bg-red-500/20'
                          title='Delete'
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className='border-t border-white/5 px-5 py-3 text-xs text-slate-500'>
            Showing {filtered.length} of {transactions.length} transactions
          </div>
        </div>
      )}

      {/* Fraud Detection Summary */}
      {Object.keys(fraudAlerts).length > 0 && (
        <div className='mt-6 rounded-3xl border border-red-400/20 bg-red-400/5 p-5'>
          <div className='flex items-start gap-3'>
            <Shield className='mt-0.5 text-red-400' size={18} />
            <div>
              <p className='font-semibold text-white'>Fraud Detection Alerts</p>
              <p className='mt-1 text-sm text-slate-300'>
                {Object.keys(fraudAlerts).length} transaction(s) flagged as potentially suspicious. Review the highlighted transactions above.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* OCR Receipt hint */}
      <div className='mt-6 rounded-3xl border border-white/10 bg-white/5 p-5 text-sm text-slate-300'>
        <div className='flex items-start gap-3'>
          <Eye className='mt-0.5 text-teal-400' size={18} />
          <div>
            <p className='font-semibold text-white'>OCR Document Verification</p>
            <p className='mt-1'>Upload receipts when adding transactions to verify amounts, dates, and counterparties automatically. Verified transactions carry more weight in loan calculations.</p>
          </div>
        </div>
      </div>

      {/* Edit Modal */}
      {editingTransaction && (
        <EditTransactionModal
          transaction={editingTransaction}
          onClose={() => setEditingTransaction(null)}
          onSave={handleUpdate}
        />
      )}

      {/* Delete Modal */}
      {deletingTransaction && (
        <DeleteConfirmModal
          transaction={deletingTransaction}
          onClose={() => setDeletingTransaction(null)}
          onDelete={handleDelete}
        />
      )}
    </div>
  );
}