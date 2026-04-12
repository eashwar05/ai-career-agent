import React from "react";
import { motion } from "motion/react";
import { 
  Terminal, 
  User, 
  Rocket, 
  Activity, 
  AlertTriangle, 
  Settings, 
  Shield,
  Database
} from "lucide-react";

interface NavItemProps {
  icon: React.ReactNode;
  label: string;
  active?: boolean;
  onClick: (e: React.MouseEvent) => void;
}

function NavItem({ icon, label, active, onClick }: NavItemProps) {
  return (
    <motion.a
      href="#"
      onClick={onClick}
      whileHover={{ x: 4 }}
      className={`flex items-center gap-4 p-3 rounded-xl transition-all duration-300 ${
        active 
          ? "text-primary bg-primary/10 border-r-2 border-primary" 
          : "text-on-surface-variant hover:bg-surface-container-highest hover:text-on-surface"
      }`}
    >
      <span className="shrink-0">{icon}</span>
      <span className="font-mono text-xs uppercase tracking-wider">{label}</span>
    </motion.a>
  );
}

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: any) => void;
}

export default function Sidebar({ activeTab, setActiveTab }: SidebarProps) {
  return (
    <aside className="fixed left-0 top-0 h-full w-64 bg-surface-container-lowest/60 backdrop-blur-2xl flex flex-col py-8 z-40 border-r border-outline-variant/10">
      <div className="px-6 mb-10 flex items-center gap-3">
        <Terminal className="text-primary w-6 h-6" />
        <h1 className="text-xl font-bold tracking-tighter text-primary font-sans uppercase">AI Career Agent</h1>
      </div>

      <div className="px-6 mb-10 flex items-center gap-4">
        <div className="w-10 h-10 rounded-xl bg-surface-container-highest flex items-center justify-center shrink-0 border border-outline-variant/10">
          <User className="text-primary w-5 h-5" />
        </div>
        <div className="overflow-hidden">
          <p className="text-xs font-bold text-primary truncate uppercase text-left">A. Architect</p>
          <p className="text-[10px] text-on-surface-variant truncate font-mono uppercase text-left">Lead Engineer</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-4 text-left">
        <p className="px-4 text-[10px] font-mono uppercase tracking-[0.2em] text-outline-variant mb-4">Core Systems</p>
        <NavItem 
          icon={<Rocket size={18} />} 
          label="Mission Center" 
          active={activeTab === 'jobs'} 
          onClick={(e) => { e.preventDefault(); setActiveTab('jobs'); }} 
        />
        <NavItem 
          icon={<Activity size={18} />} 
          label="Analytics Hub" 
          active={activeTab === 'analytics'} 
          onClick={(e) => { e.preventDefault(); setActiveTab('analytics'); }} 
        />
        <NavItem 
          icon={<AlertTriangle size={18} />} 
          label="Live Console" 
          active={activeTab === 'logs'} 
          onClick={(e) => { e.preventDefault(); setActiveTab('logs'); }} 
        />

        <div className="pt-8 mt-8 border-t border-outline-variant/10">
          <p className="px-4 text-[10px] font-mono uppercase tracking-[0.2em] text-outline-variant mb-4">Preferences</p>
          <NavItem icon={<Settings size={18} />} label="Environment" onClick={(e) => e.preventDefault()} />
          <NavItem icon={<Shield size={18} />} label="Firewall" onClick={(e) => e.preventDefault()} />
        </div>
      </nav>

      <div className="px-6 py-4 text-left">
        <div className="glass-panel p-4 rounded-xl border-primary/20 bg-primary/5">
          <div className="flex items-center gap-2 mb-2">
            <Database size={12} className="text-primary/70" />
            <p className="text-[10px] font-mono text-primary/70 uppercase">Storage</p>
          </div>
          <div className="h-1 w-full bg-surface-container-highest rounded-full mb-2 overflow-hidden">
            <motion.div 
              initial={{ width: 0 }}
              animate={{ width: "76%" }}
              transition={{ duration: 1.5, ease: "easeOut" }}
              className="h-full bg-primary" 
            />
          </div>
          <p className="text-[10px] font-mono text-on-surface-variant">76% of 10PB used</p>
        </div>
      </div>
    </aside>
  );
}
