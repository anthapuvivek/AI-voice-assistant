// pages/dashboard.jsx
import React, { useEffect, useState } from 'react';
import { chatService } from '../services/chatservice';
import { 
  Phone, 
  Clock, 
  PhoneForwarded, 
  PhoneMissed, 
  TrendingUp, 
  HelpCircle,
  Loader2 
} from 'lucide-react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell
} from 'recharts';

export const Dashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchStats = async () => {
    try {
      setLoading(true);
      const res = await chatService.getAnalytics();
      setData(res);
    } catch (err) {
      setError(err.message || 'Failed to fetch dashboard data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (loading) {
    return (
      <div className="min-h-[500px] flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-violet-500 animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-xl max-w-lg mx-auto my-12 text-center">
        <p className="font-semibold">{error}</p>
        <button onClick={fetchStats} className="mt-4 px-4 py-2 bg-rose-500 text-white rounded-lg text-sm font-semibold">
          Retry
        </button>
      </div>
    );
  }

  // Formatting chart data
  const callVolumeData = Object.entries(data.daily_volume || {}).map(([date, count]) => ({
    name: date.slice(5), // Show mm-dd
    calls: count
  }));

  const departmentData = Object.entries(data.popular_departments || {}).map(([dept, count]) => ({
    name: dept,
    transfers: count
  }));

  const COLORS = ['#8b5cf6', '#d946ef', '#6366f1', '#3b82f6'];

  const totalCalls = data.total_calls || 0;
  const missedCount = data.status_distribution?.missed || 0;
  const transferredCount = data.status_distribution?.transferred || 0;
  const completedCount = data.status_distribution?.completed || 0;
  const missedRatio = totalCalls > 0 ? Math.round((missedCount / totalCalls) * 100) : 0;
  const transferRatio = totalCalls > 0 ? Math.round((transferredCount / totalCalls) * 100) : 0;

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Total Calls */}
        <div className="glass rounded-xl p-6 flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Total Answered Calls</p>
            <h3 className="text-3xl font-bold text-slate-50 mt-2">{totalCalls}</h3>
          </div>
          <div className="p-4 bg-violet-500/10 border border-violet-500/20 rounded-xl text-violet-400">
            <Phone size={24} />
          </div>
        </div>

        {/* Avg Duration */}
        <div className="glass rounded-xl p-6 flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Avg Call Duration</p>
            <h3 className="text-3xl font-bold text-slate-50 mt-2">
              {data.average_duration ? `${Math.round(data.average_duration)}s` : '0s'}
            </h3>
          </div>
          <div className="p-4 bg-indigo-500/10 border border-indigo-500/20 rounded-xl text-indigo-400">
            <Clock size={24} />
          </div>
        </div>

        {/* Transferred rate */}
        <div className="glass rounded-xl p-6 flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Staff Transfers</p>
            <h3 className="text-3xl font-bold text-slate-50 mt-2">{transferredCount} ({transferRatio}%)</h3>
          </div>
          <div className="p-4 bg-fuchsia-500/10 border border-fuchsia-500/20 rounded-xl text-fuchsia-400">
            <PhoneForwarded size={24} />
          </div>
        </div>

        {/* Missed / Disconnected */}
        <div className="glass rounded-xl p-6 flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Missed Calls</p>
            <h3 className="text-3xl font-bold text-slate-50 mt-2">{missedCount} ({missedRatio}%)</h3>
          </div>
          <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-400">
            <PhoneMissed size={24} />
          </div>
        </div>
      </div>

      {/* Chart Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Daily Call Volume Area Chart */}
        <div className="lg:col-span-2 glass rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <TrendingUp size={16} /> Daily Call Patterns
            </h4>
          </div>
          <div className="h-72 w-full">
            {callVolumeData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={callVolumeData}>
                  <defs>
                    <linearGradient id="callsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#64748b" tickLine={false} />
                  <YAxis stroke="#64748b" tickLine={false} />
                  <Tooltip 
                    contentStyle={{ background: '#0f172a', border: '1px solid rgba(139, 92, 246, 0.25)', color: '#f8fafc' }} 
                  />
                  <Area type="monotone" dataKey="calls" stroke="#8b5cf6" fillOpacity={1} fill="url(#callsGrad)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-slate-500 text-sm">
                No historical records available.
              </div>
            )}
          </div>
        </div>

        {/* Transfer Destinations Bar Chart */}
        <div className="glass rounded-xl p-6">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2 mb-6">
            <PhoneForwarded size={16} /> Transfers by Department
          </h4>
          <div className="h-72 w-full">
            {departmentData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={departmentData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#64748b" tickLine={false} />
                  <YAxis stroke="#64748b" tickLine={false} />
                  <Tooltip 
                    contentStyle={{ background: '#0f172a', border: '1px solid rgba(139, 92, 246, 0.25)', color: '#f8fafc' }} 
                  />
                  <Bar dataKey="transfers" radius={[4, 4, 0, 0]}>
                    {departmentData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-slate-500 text-sm">
                No transfer logs present.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Top Questions / Inquiries */}
      <div className="glass rounded-xl p-6">
        <h4 className="text-sm font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2 mb-6">
          <HelpCircle size={16} /> Most Frequent Admission Enquiries
        </h4>
        {data.top_questions && data.top_questions.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-semibold">
                  <th className="py-3 px-4">User Inquiry Phrase</th>
                  <th className="py-3 px-4 text-right">Call Hits Count</th>
                </tr>
              </thead>
              <tbody>
                {data.top_questions.map((q, i) => (
                  <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-800/20 transition">
                    <td className="py-3.5 px-4 text-slate-200">"{q.text}"</td>
                    <td className="py-3.5 px-4 text-right text-violet-400 font-semibold">{q.frequency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-slate-500 text-center py-6">No caller questions indexed yet.</p>
        )}
      </div>
    </div>
  );
};
export default Dashboard;
