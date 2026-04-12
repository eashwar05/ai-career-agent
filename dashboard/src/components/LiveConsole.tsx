import { useEffect, useRef } from "react";
import { motion } from "motion/react";

interface LiveConsoleProps {
  logs: string[];
  onPurge: () => void;
  fullScreen?: boolean;
}

export default function LiveConsole({ logs, onPurge, fullScreen }: LiveConsoleProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [logs]);

  return (
    <div className={`glass-panel rounded-2xl flex flex-col border border-primary/20 glow-emerald overflow-hidden ${fullScreen ? 'h-full' : 'h-[750px] sticky top-24'}`}>
      <div className="p-5 border-b border-outline-variant/10 flex items-center justify-between bg-surface-container-lowest/40">
        <div className="flex gap-2">
          <div className="w-3 h-3 rounded-full bg-error/40 border border-error/20" />
          <div className="w-3 h-3 rounded-full bg-secondary/40 border border-secondary/20" />
          <div className="w-3 h-3 rounded-full bg-primary/40 border border-primary/20" />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono text-primary/80 uppercase tracking-tighter">LIVE_SIGNAL</span>
          <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
        </div>
      </div>

      <div ref={scrollRef} className="p-6 font-mono text-[11px] leading-relaxed overflow-y-auto flex-1 bg-surface-container-lowest/30 custom-scrollbar text-left scroll-smooth">
        {logs.length === 0 && (
          <div className="text-on-surface-variant/30 italic">
            <p>~ ant-os --heartbeat</p>
            <p>[INFO] Scanning peer nodes...</p>
            <p>[WAIT] Standby for secure telemetry flux...</p>
          </div>
        )}
        {logs.map((log, i) => (
          <motion.p 
            key={i}
            initial={{ opacity: 0, x: -5 }}
            animate={{ opacity: 1, x: 0 }}
            className={`mb-1 break-words ${
              log.includes('[ERROR]') ? 'text-error' :
              log.includes('[SUCCESS]') ? 'text-primary font-bold' :
              log.includes('[SYSTEM]') ? 'text-secondary' :
              'text-on-surface-variant'
            }`}
          >
            <span className="opacity-30 mr-2">[{new Date().toLocaleTimeString([], { hour12: false })}]</span>
            {log}
          </motion.p>
        ))}
        
        <div className="mt-6 border-t border-outline-variant/10 pt-4">
          <p className="text-on-surface-variant text-[10px] mb-2 uppercase tracking-widest opacity-50">Signal Density</p>
          <div className="space-y-2">
            <div className="flex justify-between items-center text-[10px]">
              <span className="uppercase">Incoming Streams</span>
              <span className="text-primary font-bold">ACTIVE</span>
            </div>
            <div className="h-1 w-full bg-surface-container-highest rounded-full overflow-hidden">
              <motion.div 
                animate={{ x: ["-100%", "100%"] }}
                transition={{ repeat: Infinity, duration: 2, ease: "linear" }}
                className="h-full bg-gradient-to-r from-transparent via-primary to-transparent w-1/3" 
              />
            </div>
          </div>
        </div>

        <motion.div 
          animate={{ opacity: [0, 1, 0] }}
          transition={{ repeat: Infinity, duration: 0.8 }}
          className="mt-8 w-2 h-4 bg-primary" 
        />
      </div>

      <div className="p-4 bg-surface-container-highest/30 border-t border-outline-variant/10">
        <div className="flex items-center gap-3 font-mono text-[11px] bg-surface-container-lowest/60 px-4 py-2.5 rounded-lg border border-outline-variant/10">
          <span className="text-primary font-bold">λ</span>
          <input 
            className="bg-transparent border-none focus:outline-none p-0 text-[11px] w-full text-on-surface placeholder:text-on-surface-variant/30" 
            placeholder="Execute root command..." 
            type="text"
          />
          <button onClick={onPurge} className="text-[9px] text-on-surface-variant hover:text-primary uppercase font-bold tracking-widest transition-colors">Purge</button>
        </div>
      </div>
    </div>
  );
}
