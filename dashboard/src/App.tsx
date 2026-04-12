import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import KPICard from "./components/KPICard";
import TransmissionTable from "./components/TransmissionTable";
import AutomationPipeline from "./components/AutomationPipeline";
import LiveConsole from "./components/LiveConsole";
import { Send, MessageSquare, Zap, Bot } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

export default function App() {
  const [activeTab, setActiveTab] = useState<'jobs' | 'analytics' | 'logs'>('jobs');
  const [jobs, setJobs] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchJobs();
    fetchAnalytics();
  }, []);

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
    if (!confirm("Are you sure you want to delete this transmission node?")) return;
    try {
      await axios.delete(`${API_BASE}/jobs/${id}`);
      fetchJobs();
      setLogs(prev => [...prev, `[SYSTEM] Node ${id} decommissioned.`]);
    } catch (err) {
      console.error("Failed to delete job", err);
    }
  };

  return (
    <div className="min-h-screen flex bg-surface text-on-surface selection:bg-primary/30 selection:text-primary overflow-x-hidden">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      
      <main className="ml-64 flex-1 flex flex-col min-h-screen">
        <Header 
          searchTerm={searchTerm} 
          setSearchTerm={setSearchTerm} 
          onRunIngestion={() => runPhase('1')} 
        />
        
        <div className="p-10 max-w-[1800px] mx-auto w-full flex-1">
          {/* Welcome Header */}
          <header className="mb-10 flex items-end justify-between gap-6">
            <div className="text-left">
              <div className="flex items-center gap-2 mb-2">
                <span className="px-2 py-0.5 rounded-full bg-primary/10 text-primary font-mono text-[10px] tracking-widest uppercase">System Status: Optimal</span>
                <span className="text-outline-variant text-[10px] font-mono">•</span>
                <span className="text-outline-variant text-[10px] font-mono uppercase">Last Sync: Active</span>
              </div>
              <h2 className="text-5xl font-extrabold tracking-tight text-on-surface uppercase">Mission Dashboard</h2>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="flex -space-x-3">
                <div className="w-10 h-10 rounded-full border-2 border-surface bg-surface-container-high flex items-center justify-center text-xs font-bold">JD</div>
                <div className="w-10 h-10 rounded-full border-2 border-surface bg-surface-container-high flex items-center justify-center text-xs font-bold">MK</div>
                <div className="w-10 h-10 rounded-full border-2 border-surface bg-primary flex items-center justify-center text-xs font-bold text-on-primary">
                  +{jobs.length > 2 ? jobs.length - 2 : '0'}
                </div>
              </div>
              <button 
                onClick={() => runPhase('1')}
                className="bg-primary text-on-primary px-6 py-3 rounded-xl font-bold text-sm hover:opacity-90 transition-all hover:scale-[1.02] active:scale-95 flex items-center gap-2 shadow-lg shadow-primary/20 uppercase"
              >
                <span className="material-symbols-outlined text-sm">download</span>
                Run Ingestion
              </button>
            </div>
          </header>

          {activeTab === 'jobs' ? (
            <>
              {/* KPI Grid */}
              <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
                <KPICard 
                  icon={<Send size={20} />} 
                  label="Total Transmissions" 
                  value={jobs.length.toString()} 
                  trend="+12.4% Δ" 
                  color="primary" 
                  chart 
                />
                <KPICard 
                  icon={<MessageSquare size={20} />} 
                  label="Active Interviews" 
                  value={jobs.filter(j => j.status === 'INTERVIEW').length.toString()} 
                  trend="Stable State" 
                  color="secondary" 
                  chart 
                />
                <KPICard 
                  icon={<Zap size={20} />} 
                  label="Mission Success" 
                  value={analytics ? `${analytics.success_rate.toFixed(1)}%` : '94.8%'} 
                  trend="99.9% Uptime" 
                  color="tertiary" 
                  progress={analytics ? analytics.success_rate : 94.8} 
                />
                <KPICard 
                  icon={<Bot size={20} />} 
                  label="Automation Health" 
                  value="Active Engine" 
                  trend="Live" 
                  color="primary" 
                />
              </section>

              {/* Main Workspace Layout */}
              <div className="grid grid-cols-1 xl:grid-cols-4 gap-8 mb-10">
                <div className="xl:col-span-3 flex flex-col gap-8">
                  <TransmissionTable 
                    jobs={jobs.filter(j => 
                      j.title?.toLowerCase().includes(searchTerm.toLowerCase()) || 
                      j.company_name?.toLowerCase().includes(searchTerm.toLowerCase())
                    )} 
                    onRunPhase={runPhase}
                    onDelete={deleteJob}
                  />
                  <AutomationPipeline analytics={analytics} />
                </div>
                
                <div className="xl:col-span-1">
                  <LiveConsole logs={logs} onPurge={() => setLogs([])} />
                </div>
              </div>
            </>
          ) : activeTab === 'analytics' ? (
            <div className="animate-in fade-in duration-500">
               <AutomationPipeline analytics={analytics} />
               <div className="mt-10 p-10 glass-panel rounded-2xl border-primary/10">
                  <h3 className="text-2xl font-bold mb-6 uppercase">Telemetry Insights</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-10 h-[400px]">
                      {/* RECHARTS HERE if needed */}
                      <p className="text-center py-20 text-on-surface-variant font-mono uppercase tracking-widest opacity-50 italic underline">Analysis system online. Standby for deep-space telemetry...</p>
                  </div>
               </div>
            </div>
          ) : (
            <div className="animate-in fade-in duration-500 h-[800px]">
                <LiveConsole logs={logs} onPurge={() => setLogs([])} fullScreen />
            </div>
          )}
        </div>
      </main>

      {/* Global Decoration */}
      <div className="fixed top-0 right-0 w-[800px] h-[800px] bg-primary/10 rounded-full blur-[160px] -z-10 pointer-events-none opacity-50" />
      <div className="fixed bottom-0 left-0 w-[600px] h-[600px] bg-secondary/10 rounded-full blur-[160px] -z-10 pointer-events-none opacity-50" />
      <div className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[1200px] h-[800px] bg-tertiary/5 rounded-full blur-[200px] -z-10 pointer-events-none opacity-30" />
    </div>
  );
}
