// pages/calls.jsx
import React, { useEffect, useState } from 'react';
import { chatService } from '../services/chatservice';
import { 
  Search, 
  ChevronDown, 
  ChevronUp, 
  PhoneCall, 
  Clock, 
  CheckCircle2, 
  HelpCircle, 
  AlertTriangle,
  User,
  Sparkles,
  Loader2
} from 'lucide-react';

export const Calls = () => {
  const [calls, setCalls] = useState([]);
  const [expandedCallId, setExpandedCallId] = useState(null);
  const [transcripts, setTranscripts] = useState({});
  const [loading, setLoading] = useState(true);
  const [transcriptsLoading, setTranscriptsLoading] = useState(false);
  const [filter, setFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [error, setError] = useState('');

  const fetchCalls = async () => {
    try {
      setLoading(true);
      const res = await chatService.getCalls(statusFilter || null);
      setCalls(res);
    } catch (err) {
      setError(err.message || 'Failed to load call logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCalls();
  }, [statusFilter]);

  const toggleExpand = async (callId) => {
    if (expandedCallId === callId) {
      setExpandedCallId(null);
      return;
    }

    setExpandedCallId(callId);

    // If transcripts already fetched, don't fetch again
    if (transcripts[callId]) return;

    try {
      setTranscriptsLoading(true);
      const data = await chatService.getCallTranscript(callId);
      setTranscripts(prev => ({ ...prev, [callId]: data }));
    } catch (err) {
      console.error('Failed to load call transcript', err);
    } finally {
      setTranscriptsLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'completed':
        return (
          <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center gap-1.5 w-fit">
            <CheckCircle2 size={12} /> Resolved
          </span>
        );
      case 'transferred':
        return (
          <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-violet-500/10 border border-violet-500/20 text-violet-400 flex items-center gap-1.5 w-fit">
            <PhoneCall size={12} /> Transferred
          </span>
        );
      case 'missed':
      default:
        return (
          <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-rose-500/10 border border-rose-500/20 text-rose-400 flex items-center gap-1.5 w-fit">
            <AlertTriangle size={12} /> Missed
          </span>
        );
    }
  };

  const filteredCalls = calls.filter(c => {
    const num = c.caller_number.toLowerCase();
    const target = c.transferred_to ? c.transferred_to.toLowerCase() : '';
    const q = filter.toLowerCase();
    return num.includes(q) || target.includes(q);
  });

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Search and Filters Header */}
      <div className="flex flex-col md:flex-row gap-4 justify-between items-center bg-slate-900/40 p-4 border border-slate-800/80 rounded-xl">
        <div className="relative w-full md:max-w-md">
          <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400">
            <Search size={18} />
          </span>
          <input
            type="text"
            placeholder="Search by number or forwarding target..."
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="w-full pl-10 pr-4 py-2 rounded-lg glass-input text-sm"
          />
        </div>

        <div className="flex gap-4 w-full md:w-auto">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-4 py-2 rounded-lg glass-input text-sm w-full md:w-48"
          >
            <option value="">All Statuses</option>
            <option value="completed">Resolved</option>
            <option value="transferred">Transferred</option>
            <option value="missed">Missed</option>
          </select>
        </div>
      </div>

      {/* Main List */}
      {loading ? (
        <div className="min-h-[300px] flex items-center justify-center">
          <Loader2 className="w-8 h-8 text-violet-500 animate-spin" />
        </div>
      ) : error ? (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-400 text-center rounded-xl">
          {error}
        </div>
      ) : filteredCalls.length === 0 ? (
        <div className="p-12 text-center text-slate-500 text-sm glass rounded-xl">
          No matching call records found.
        </div>
      ) : (
        <div className="space-y-4">
          {filteredCalls.map((c) => {
            const isExpanded = expandedCallId === c.id;
            return (
              <div 
                key={c.id} 
                className="glass rounded-xl border border-slate-800/80 overflow-hidden transition-all duration-300 hover:border-violet-500/20"
              >
                {/* Header Row summary */}
                <div 
                  onClick={() => toggleExpand(c.id)}
                  className="p-5 flex flex-wrap items-center justify-between cursor-pointer gap-4 hover:bg-slate-800/10 select-none"
                >
                  <div className="flex items-center gap-4">
                    <div className={`p-3 rounded-lg ${isExpanded ? 'bg-violet-500/20 text-violet-400' : 'bg-slate-800 text-slate-400'}`}>
                      <PhoneCall size={20} />
                    </div>
                    <div>
                      <h4 className="font-bold text-slate-100">{c.caller_number}</h4>
                      <p className="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
                        <Clock size={12} /> {new Date(c.start_time).toLocaleString()}
                        {c.duration && ` • Duration: ${Math.round(c.duration)}s`}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-6">
                    <div className="flex flex-col items-end gap-1">
                      {getStatusBadge(c.status)}
                      {c.status === 'transferred' && (
                        <p className="text-xs text-violet-400 font-semibold">
                          To: {c.transferred_to}
                        </p>
                      )}
                    </div>
                    {isExpanded ? <ChevronUp size={20} className="text-slate-400" /> : <ChevronDown size={20} className="text-slate-400" />}
                  </div>
                </div>

                {/* Expanded details container */}
                {isExpanded && (
                  <div className="border-t border-slate-800/80 bg-slate-950/40 p-6 space-y-6">
                    <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 border-b border-slate-800/60 pb-3">
                      Dialogue Transcript turns
                    </h5>

                    {transcriptsLoading && !transcripts[c.id] ? (
                      <div className="flex justify-center py-6">
                        <Loader2 className="w-6 h-6 text-violet-500 animate-spin" />
                      </div>
                    ) : !transcripts[c.id] || transcripts[c.id].length === 0 ? (
                      <p className="text-sm text-slate-500 text-center py-4">No dialogue lines recorded for this session.</p>
                    ) : (
                      <div className="space-y-4 max-h-96 overflow-y-auto pr-2">
                        {transcripts[c.id].map((t, idx) => {
                          if (t.speaker === 'system') {
                            return (
                              <div key={idx} className="flex justify-center">
                                <span className="px-3 py-1 rounded bg-slate-800/50 border border-slate-800 text-[10px] uppercase font-bold tracking-widest text-slate-400">
                                  System Event: {t.text}
                                </span>
                              </div>
                            );
                          }

                          const isUser = t.speaker === 'user';
                          return (
                            <div key={idx} className={`flex gap-3 max-w-[85%] ${isUser ? 'ml-auto flex-row-reverse' : 'mr-auto'}`}>
                              <div className={`p-2.5 rounded-lg text-slate-400 flex-shrink-0 self-end ${isUser ? 'bg-violet-500/10 border border-violet-500/20' : 'bg-slate-800 border border-slate-700/50'}`}>
                                {isUser ? <User size={16} /> : <Sparkles size={16} />}
                              </div>
                              <div className={`p-4 rounded-2xl text-sm leading-relaxed ${isUser ? 'bg-violet-600 text-white rounded-br-none' : 'bg-slate-900 text-slate-100 border border-slate-800 rounded-bl-none'}`}>
                                <p className="font-semibold text-xs mb-1 text-slate-300">
                                  {isUser ? 'Caller' : 'Receptionist AI'}
                                </p>
                                <p className="font-medium">"{t.text}"</p>
                                <span className="block text-[10px] text-slate-400/80 text-right mt-1.5">
                                  {new Date(t.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
export default Calls;
