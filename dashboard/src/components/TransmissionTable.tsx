import { motion } from "motion/react";
import { Filter, FileText, Play, Terminal, Trash2, Box, Download, ExternalLink } from "lucide-react";

interface TransmissionTableProps {
  jobs: any[];
  onRunPhase: (phase: string, jobId: number) => void;
  onDelete: (id: number) => void;
}

export default function TransmissionTable({ jobs, onRunPhase, onDelete }: TransmissionTableProps) {
  return (
    <div className="glass-panel rounded-2xl overflow-hidden flex flex-col border-outline-variant/10">
      <div className="p-8 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-low/30">
        <div className="flex items-center gap-4 text-left">
          <h4 className="font-bold text-xl tracking-tight uppercase">Active Transmissions</h4>
          <span className="px-2 py-0.5 rounded bg-surface-container-highest text-[10px] font-mono text-on-surface-variant uppercase tracking-widest leading-none">Total: {jobs.length} Nodes</span>
        </div>
        <div className="flex gap-3">
          <button className="flex items-center bg-surface-container-low px-3 py-1.5 rounded-lg border border-outline-variant/10 text-[10px] font-mono hover:bg-surface-container-high transition-colors uppercase">
            <Filter size={14} className="mr-2" />
            Filter
          </button>
          <button className="text-xs font-mono px-4 py-1.5 rounded bg-surface-container-highest border border-outline-variant/20 hover:bg-surface-container-high transition-colors uppercase">CSV</button>
          <button className="text-xs font-mono px-4 py-1.5 rounded bg-surface-container-highest border border-outline-variant/20 hover:bg-surface-container-high transition-colors uppercase">JSON</button>
        </div>
      </div>

      <div className="overflow-x-auto custom-scrollbar">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-surface-container-low/50">
              <th className="px-8 py-5 text-xs font-mono text-on-surface-variant uppercase tracking-[0.2em]">Identifier</th>
              <th className="px-8 py-5 text-xs font-mono text-on-surface-variant uppercase tracking-[0.2em]">Match Score</th>
              <th className="px-8 py-5 text-xs font-mono text-on-surface-variant uppercase tracking-[0.2em]">Status</th>
              <th className="px-8 py-5 text-xs font-mono text-on-surface-variant uppercase tracking-[0.2em] text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-outline-variant/10">
            {jobs.length === 0 && (
              <tr>
                <td colSpan={4} className="px-8 py-20 text-center text-on-surface-variant font-mono text-xs uppercase opacity-50 italic">
                  No transmissions found in current sector. Standby for deep-space probe results...
                </td>
              </tr>
            )}
            {jobs.map((job, idx) => (
              <motion.tr 
                key={job.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
                className="hover:bg-primary/5 transition-colors group"
              >
                <td className="px-8 py-6">
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-surface-container-highest flex items-center justify-center border border-outline-variant/10 group-hover:border-primary/30 transition-colors">
                      <Box className={`w-5 h-5 ${job.score >= 80 ? 'text-primary' : 'text-secondary'}`} />
                    </div>
                    <div className="text-left max-w-[300px]">
                      <a 
                        href={job.apply_url || '#'} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="font-mono text-sm font-bold truncate block hover:text-primary transition-colors flex items-center gap-2 group/link"
                      >
                        {job.title}
                        <ExternalLink size={12} className="opacity-0 group-hover/link:opacity-100 transition-opacity" />
                      </a>
                      <p className="text-[10px] text-on-surface-variant uppercase font-mono tracking-wider">{job.company_name}</p>
                    </div>
                  </div>
                </td>
                <td className="px-8 py-6">
                  <div className="flex items-center gap-3">
                    <div className="relative w-10 h-10">
                      <svg className="w-full h-full transform -rotate-90">
                        <circle className="text-surface-container-highest" cx="20" cy="20" fill="transparent" r="18" stroke="currentColor" strokeWidth="3" />
                        <motion.circle 
                          initial={{ strokeDashoffset: 113 }}
                          animate={{ strokeDashoffset: 113 - (113 * (job.score || 0) / 100) }}
                          transition={{ duration: 1.5, delay: 0.5 }}
                          className={job.score >= 80 ? 'text-primary' : 'text-secondary'}
                          cx="20" cy="20" fill="transparent" r="18" stroke="currentColor" strokeDasharray="113" strokeWidth="3" 
                        />
                      </svg>
                      <span className="absolute inset-0 flex items-center justify-center text-[10px] font-bold font-mono">{job.score || 0}</span>
                    </div>
                    <span className={`text-xs font-mono uppercase ${job.score >= 80 ? 'text-primary' : 'text-on-surface-variant'}`}>
                      {job.score >= 80 ? 'Optimal' : 'Checking'}
                    </span>
                  </div>
                </td>
                <td className="px-8 py-6">
                  <span className={`px-3 py-1 rounded text-[10px] font-mono border ${
                    job.status === 'APPLIED' ? 'bg-primary/10 text-primary border-primary/20' : 
                    job.status === 'REJECT' ? 'bg-error/10 text-error border-error/20' : 
                    'bg-secondary/10 text-secondary border-secondary/20'
                  }`}>
                    {job.status || 'PENDING'}
                  </span>
                </td>
                <td className="px-8 py-6 text-right">
                  <div className="flex items-center justify-end gap-1.5 opacity-60 group-hover:opacity-100 transition-opacity">
                    <button 
                      onClick={() => onRunPhase('3', job.id)}
                      className="p-1.5 hover:bg-primary/20 rounded-lg transition-colors group/btn" 
                      title="Tailor Resume (Ph 3)"
                    >
                      <FileText className="text-on-surface-variant group-hover/btn:text-primary transition-colors w-4 h-4" />
                    </button>
                    {job.status === 'RESUME_GENERATED' && job.resume_url && (
                      <a 
                        href={job.resume_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1.5 hover:bg-primary/20 rounded-lg transition-colors group/btn flex items-center justify-center" 
                        title="Download Resume"
                      >
                        <Download className="text-primary transition-colors w-4 h-4" />
                      </a>
                    )}
                    <button 
                      onClick={() => onRunPhase('5', job.id)}
                      className="p-1.5 hover:bg-primary/20 rounded-lg transition-colors group/btn" 
                      title="Autofill Application (Ph 5)"
                    >
                      <Play className="text-on-surface-variant group-hover/btn:text-primary transition-colors w-4 h-4" />
                    </button>
                    <button 
                      onClick={() => onRunPhase('6', job.id)}
                      className="p-1.5 hover:bg-primary/20 rounded-lg transition-colors group/btn" 
                      title="Interview Prep (Ph 6)"
                    >
                      <Terminal className="text-on-surface-variant group-hover/btn:text-primary transition-colors w-4 h-4" />
                    </button>
                    <button 
                      onClick={() => onDelete(job.id)}
                      className="p-1.5 hover:bg-error/20 rounded-lg transition-colors group/btn" 
                      title="Decommission Node"
                    >
                      <Trash2 className="text-on-surface-variant group-hover/btn:text-error transition-colors w-4 h-4" />
                    </button>
                  </div>
                </td>
              </motion.tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
