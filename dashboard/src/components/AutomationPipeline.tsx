import React from "react";
import { motion } from "motion/react";
import { Search, RefreshCw, Sparkles, Rocket } from "lucide-react";

interface AutomationPipelineProps {
  analytics?: any;
}

export default function AutomationPipeline({ analytics }: AutomationPipelineProps) {
  const coreLoad = analytics ? (analytics.success_rate + 10).toFixed(2) : "88.42";

  return (
    <section className="glass-panel p-10 rounded-2xl border-primary/10">
      <div className="flex flex-col lg:flex-row gap-16 items-center">
        <div className="w-full lg:w-2/5 text-left">
          <h5 className="text-3xl font-extrabold mb-4 tracking-tight uppercase">Automation Pipeline</h5>
          <p className="text-on-surface-variant text-sm mb-8 leading-relaxed">
            Continuous neural processing at 1.4 Exaflops. Candidate matching and orbital deployment are currently operating within nominal parameters.
          </p>
          
          <div className="space-y-6">
            <div className="flex justify-between items-center text-xs font-mono">
              <span className="flex items-center gap-2">
                <div className="w-1 h-1 bg-primary rounded-full" /> 
                CORE LOAD
              </span>
              <span className="text-primary font-bold">{coreLoad}%</span>
            </div>
            
            <div className="w-full h-2 bg-surface-container-lowest rounded-full overflow-hidden">
              <motion.div 
                initial={{ width: 0 }}
                animate={{ width: `${coreLoad}%` }}
                transition={{ duration: 2, ease: "easeInOut" }}
                className="bg-primary h-full relative"
              >
                <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent animate-shimmer" />
              </motion.div>
            </div>

            <div className="flex gap-4">
              <div className="flex-1 p-4 rounded-xl bg-surface-container-low border border-outline-variant/5">
                <p className="text-[10px] font-mono text-on-surface-variant mb-1 uppercase tracking-widest leading-none">IO RATE</p>
                <p className="text-lg font-bold font-mono">2.4 GB/s</p>
              </div>
              <div className="flex-1 p-4 rounded-xl bg-surface-container-low border border-outline-variant/5">
                <p className="text-[10px] font-mono text-on-surface-variant mb-1 uppercase tracking-widest leading-none">LATENCY</p>
                <p className="text-lg font-bold font-mono">0.02 ms</p>
              </div>
            </div>
          </div>
        </div>

        <div className="w-full lg:w-3/5 flex justify-between relative px-4">
          <div className="absolute top-1/2 left-0 w-full h-[2px] bg-gradient-to-r from-primary/40 via-primary/20 to-outline-variant/10 -translate-y-1/2 z-0" />
          
          <PipelineStep icon={<Search size={20} />} label="Scout" status="ACTIVE" active />
          <PipelineStep icon={<RefreshCw size={20} />} label="Parse" status="ACTIVE" active />
          <PipelineStep icon={<Sparkles size={20} />} label="Match" status="PROCESSING" processing />
          <PipelineStep icon={<Rocket size={20} />} label="Deploy" status="QUEUED" />
        </div>
      </div>
    </section>
  );
}

interface PipelineStepProps {
  icon: React.ReactNode;
  label: string;
  status: string;
  active?: boolean;
  processing?: boolean;
}

function PipelineStep({ icon, label, status, active, processing }: PipelineStepProps) {
  return (
    <div className="relative z-10 flex flex-col items-center gap-4">
      <motion.div 
        whileHover={{ scale: 1.1 }}
        className={`w-14 h-14 rounded-2xl flex items-center justify-center shadow-xl transition-all duration-300 ${
          active 
            ? "bg-primary text-on-primary shadow-primary/30" 
            : processing 
              ? "bg-surface-container-high border-2 border-primary text-primary" 
              : "bg-surface-container-lowest border-2 border-outline-variant/30 text-on-surface-variant"
        }`}
      >
        {icon}
      </motion.div>
      <div className="text-center">
        <span className={`text-xs font-mono font-bold uppercase tracking-widest block ${active || processing ? 'text-primary' : 'text-on-surface-variant'}`}>
          {label}
        </span>
        <span className={`text-[9px] font-mono uppercase ${active ? 'text-primary/60' : 'text-on-surface-variant/40'}`}>
          {status}
        </span>
      </div>
    </div>
  );
}
