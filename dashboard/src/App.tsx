import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { 
  Briefcase, 
  BarChart2, 
  Terminal, 
  Play, 
  FileText, 
  Trash2, 
  ChevronRight, 
  Search,
  CheckCircle,
  Clock,
  AlertCircle,
  Eye
} from 'lucide-react';
import { 
  FunnelChart, 
  Funnel, 
  LabelList, 
  Tooltip, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid,
  ResponsiveContainer,
  Cell
} from 'recharts';

const API_BASE = "http://localhost:8000/api";

export default function App() {
  const [activeTab, setActiveTab] = useState<'jobs' | 'analytics'>('jobs');
  const [jobs, setJobs] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [activeProcess, setActiveProcess] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedDoc, setSelectedDoc] = useState<{ type: 'pdf' | 'md', name: string } | null>(null);
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchJobs();
    fetchAnalytics();
  }, []);

  useEffect(() => {
    if (logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  const fetchJobs = async () => {
    try {
      const res = await axios.get(`${API_BASE}/jobs`);
      setJobs(res.data);
    } catch (err) {
      console.error("Failed to fetch jobs", err);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const res = await axios.get(`${API_BASE}/analytics`);
      setAnalytics(res.data);
    } catch (err) {
      console.error("Failed to fetch analytics", err);
    }
  };

  const runPhase = async (phase: string, jobId?: number) => {
    try {
      setLogs(prev => [...prev, `[SYSTEM] Launching Phase ${phase}...`]);
      const res = await axios.post(`${API_BASE}/run/${phase}${jobId ? `/${jobId}` : ''}`);
      const processId = res.data.process_id;
      setActiveProcess(processId);
      
      const eventSource = new EventSource(`${API_BASE}/stream/${processId}`);
      eventSource.onmessage = (event) => {
        setLogs(prev => [...prev, event.data]);
        if (event.data.includes("Process Finished")) {
          eventSource.close();
          fetchJobs();
          fetchAnalytics();
        }
      };
      eventSource.onerror = () => {
        eventSource.close();
      };
    } catch (err) {
      setLogs(prev => [...prev, `[ERROR] Failed to start phase ${phase}`]);
    }
  };

  const deleteJob = async (id: number) => {
    if (!confirm("Are you sure you want to delete this job?")) return;
    await axios.delete(`${API_BASE}/jobs/${id}`);
    fetchJobs();
  };

  const filteredJobs = jobs.filter(j => 
    j.company_name?.toLowerCase().includes(searchTerm.toLowerCase()) || 
    j.title?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const StatusBadge = ({ status }: { status: string }) => {
    const styles: any = {
      'APPLIED': 'bg-emerald-500/20 text-emerald-400 border-emerald-500/50',
      'REJECT': 'bg-red-500/20 text-red-400 border-red-500/50',
      'pending_review': 'bg-slate-500/20 text-slate-400 border-slate-500/50',
      'PROCEED': 'bg-blue-500/20 text-blue-400 border-blue-500/50',
      'RESUME_GENERATED': 'bg-purple-500/20 text-purple-400 border-purple-500/50',
    };
    return (
      <span className={`px-2 py-1 rounded border text-xs font-medium ${styles[status] || styles.pending_review}`}>
        {status}
      </span>
    );
  };

  return (
    <div className="flex h-screen bg-slate-900 text-slate-100 font-sans overflow-hidden">
      {/* Sidebar */}
      <div className="w-64 bg-slate-800 border-r border-slate-700 flex flex-col">
        <div className="p-6 border-b border-slate-700">
          <h1 className="text-xl font-bold flex items-center gap-2 text-emerald-500">
            <Briefcase size={24} /> Antigravity
          </h1>
          <p className="text-xs text-slate-400 mt-1 uppercase tracking-wider">Command Center</p>
        </div>
        
        <nav className="flex-1 p-4 space-y-2">
          <button 
            onClick={() => setActiveTab('jobs')}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-all ${activeTab === 'jobs' ? 'bg-emerald-500 text-white shadow-lg' : 'hover:bg-slate-700 text-slate-400'}`}
          >
            <Briefcase size={20} /> Jobs Dashboard
          </button>
          <button 
            onClick={() => setActiveTab('analytics')}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-all ${activeTab === 'analytics' ? 'bg-emerald-500 text-white shadow-lg' : 'hover:bg-slate-700 text-slate-400'}`}
          >
            <BarChart2 size={20} /> Analytics Hub
          </button>
        </nav>

        <div className="p-4 border-t border-slate-700 space-y-2">
          <p className="text-xs font-semibold text-slate-500 uppercase px-4 mb-2">Global Actions</p>
          <button 
            onClick={() => runPhase('1')}
            className="w-full flex items-center justify-between px-4 py-2 hover:bg-slate-700 rounded text-sm transition-colors text-slate-300"
          >
            <span>Ph 1: Ingestion</span>
            <Play size={14} className="text-emerald-500" />
          </button>
          <button 
            onClick={() => runPhase('2')}
            className="w-full flex items-center justify-between px-4 py-2 hover:bg-slate-700 rounded text-sm transition-colors text-slate-300"
          >
            <span>Ph 2: Evaluation</span>
            <Play size={14} className="text-emerald-500" />
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top bar */}
        <header className="h-16 bg-slate-800 border-b border-slate-700 flex items-center justify-between px-8">
          <div className="flex items-center gap-4 flex-1">
            <div className="relative w-full max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
              <input 
                type="text" 
                placeholder="Search jobs, companies, or roles..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-full py-2 pl-10 pr-4 text-sm focus:outline-none focus:border-emerald-500 transition-colors"
              />
            </div>
          </div>
          
          <div className="flex items-center gap-6">
            <div className="text-right">
              <p className="text-xs text-slate-500 uppercase">Live Pipeline</p>
              <div className="flex items-center gap-2 mt-1">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                <span className="text-sm font-medium">Ready for Dispatch</span>
              </div>
            </div>
          </div>
        </header>

        {/* View Area */}
        <main className="flex-1 overflow-y-auto p-8 custom-scrollbar">
          {activeTab === 'jobs' ? (
            <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {[
                  { label: 'Total Jobs', value: jobs.length, icon: Briefcase, color: 'text-blue-400' },
                  { label: 'Applied', value: jobs.filter(j => j.status === 'APPLIED').length, icon: CheckCircle, color: 'text-emerald-400' },
                  { label: 'Pending AI', value: jobs.filter(j => j.status === 'pending_review').length, icon: Clock, color: 'text-amber-400' },
                  { label: 'Interviews', value: jobs.filter(j => j.status === 'INTERVIEW').length, icon: AlertCircle, color: 'text-purple-400' },
                ].map((stat, i) => (
                  <div key={i} className="bg-slate-800 p-4 rounded-xl border border-slate-700">
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-slate-400">{stat.label}</p>
                      <stat.icon size={20} className={stat.color} />
                    </div>
                    <p className="text-2xl font-bold mt-2">{stat.value}</p>
                  </div>
                ))}
              </div>

              <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden shadow-2xl">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-slate-900/50 border-b border-slate-700">
                      <th className="px-6 py-4 text-xs font-semibold uppercase text-slate-500">Job Details</th>
                      <th className="px-6 py-4 text-xs font-semibold uppercase text-slate-500">Status</th>
                      <th className="px-6 py-4 text-xs font-semibold uppercase text-slate-500">Match Score</th>
                      <th className="px-6 py-4 text-xs font-semibold uppercase text-slate-500">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700">
                    {filteredJobs.map((job) => (
                      <tr key={job.id} className="hover:bg-slate-700/30 transition-colors">
                        <td className="px-6 py-4">
                          <div className="font-semibold text-slate-200">{job.title}</div>
                          <div className="text-sm text-slate-500">{job.company_name} • {job.location}</div>
                        </td>
                        <td className="px-6 py-4">
                          <StatusBadge status={job.status} />
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-2 bg-slate-700 rounded-full overflow-hidden">
                              <div 
                                className={`h-full ${job.score >= 80 ? 'bg-emerald-500' : 'bg-amber-500'}`}
                                style={{ width: `${job.score || 0}%` }}
                              ></div>
                            </div>
                            <span className="text-sm font-medium">{job.score || 0}%</span>
                          </div>
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            <button 
                              onClick={() => runPhase('3', job.id)}
                              className="p-2 hover:bg-slate-600 rounded text-slate-400 hover:text-emerald-400 transition-all"
                              title="Trigger Tailoring"
                            >
                              <FileText size={18} />
                            </button>
                            <button 
                              onClick={() => runPhase('5', job.id)}
                              className="p-2 hover:bg-slate-600 rounded text-slate-400 hover:text-blue-400 transition-all"
                              title="Trigger Autofill"
                            >
                              <Play size={18} />
                            </button>
                            <button 
                              onClick={() => runPhase('6', job.id)}
                              className="p-2 hover:bg-slate-600 rounded text-slate-400 hover:text-purple-400 transition-all"
                              title="Interview Prep"
                            >
                              <Terminal size={18} />
                            </button>
                            <button 
                              onClick={() => deleteJob(job.id)}
                              className="p-2 hover:bg-slate-600 rounded text-slate-400 hover:text-red-400 transition-all"
                            >
                              <Trash2 size={18} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="space-y-8 animate-in fade-in duration-500">
               <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                  {/* Funnel Chart */}
                  <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 h-[400px]">
                    <h3 className="text-lg font-bold mb-6 flex items-center gap-2">
                      <BarChart2 size={20} className="text-emerald-500" /> Pipeline Funnel
                    </h3>
                    <ResponsiveContainer width="100%" height="100%">
                      <FunnelChart>
                        <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }} />
                        <Funnel
                          dataKey="value"
                          data={[
                            { name: 'Ingested', value: analytics?.funnel.ingested, fill: '#64748b' },
                            { name: 'Tailored', value: analytics?.funnel.tailored, fill: '#a855f7' },
                            { name: 'Applied', value: analytics?.funnel.applied, fill: '#10b981' },
                            { name: 'Interviews', value: analytics?.funnel.interviews, fill: '#3b82f6' },
                          ]}
                          isAnimationActive
                        >
                          <LabelList position="right" fill="#94a3b8" stroke="none" dataKey="name" />
                        </Funnel>
                      </FunnelChart>
                    </ResponsiveContainer>
                  </div>

                  {/* Skills Heatmap */}
                  <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 h-[400px]">
                    <h3 className="text-lg font-bold mb-6 flex items-center gap-2">
                      <Terminal size={20} className="text-emerald-500" /> Skill Heatmap
                    </h3>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={Object.entries(analytics?.skills || {}).map(([name, value]) => ({ name, value }))} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                        <XAxis type="number" hide />
                        <YAxis dataKey="name" type="category" stroke="#94a3b8" />
                        <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }} />
                        <Bar dataKey="value">
                          {Object.entries(analytics?.skills || {}).map((_entry, index) => (
                            <Cell key={`cell-${index}`} fill={index % 2 === 0 ? '#10b981' : '#3b82f6'} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
               </div>
            </div>
          )}
        </main>

        {/* Console / Log Stream */}
        <div className="h-[200px] bg-black border-t border-slate-700 p-4 font-mono text-sm overflow-y-auto custom-scrollbar">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-slate-500 flex items-center gap-2">
              <Terminal size={12} /> LIVE ENGINE OUTPUT {activeProcess ? `— ID: ${activeProcess}` : ''}
            </span>
            <button onClick={() => setLogs([])} className="text-xs text-slate-600 hover:text-slate-400 capitalize">clear buffer</button>
          </div>
          {logs.length === 0 && <p className="text-slate-800 italic">Standby for signal...</p>}
          {logs.map((log, i) => (
            <div key={i} className="mb-1">
              <span className="text-slate-600 mr-2">[{new Date().toLocaleTimeString()}]</span>
              <span className={log.includes("[ERROR]") ? "text-red-400" : log.includes("[SUCCESS]") ? "text-emerald-400" : "text-slate-300"}>
                {log}
              </span>
            </div>
          ))}
          <div ref={logEndRef} />
        </div>
      </div>
    </div>
  );
}
