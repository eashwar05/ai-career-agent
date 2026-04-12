import React from "react";
import { motion } from "motion/react";
import { Send, MessageSquare, Zap, Bot } from "lucide-react";

interface KPICardProps {
  icon: React.ReactNode;
  label: string;
  value: string;
  trend?: string;
  color: "primary" | "secondary" | "tertiary";
  chart?: boolean;
  progress?: number;
}

export default function KPICard({ icon, label, value, trend, color, chart, progress }: KPICardProps) {
  const colorClasses = {
    primary: "text-primary bg-primary/10 border-primary/20",
    secondary: "text-secondary bg-secondary/10 border-secondary/20",
    tertiary: "text-tertiary bg-tertiary/10 border-tertiary/20",
  };

  const barColors = {
    primary: "bg-primary/40",
    secondary: "bg-secondary/40",
    tertiary: "bg-tertiary/40",
  };

  return (
    <motion.div 
      whileHover={{ y: -4 }}
      className={`glass-panel p-8 rounded-2xl relative overflow-hidden group ${color === 'primary' ? 'glow-emerald' : ''}`}
    >
      <div className="relative z-10">
        <div className="flex justify-between items-start mb-6">
          <div className={`p-3 rounded-xl ${colorClasses[color]}`}>
            {icon}
          </div>
          {trend && (
            <span className={`text-[10px] font-mono px-2 py-1 rounded-lg ${colorClasses[color]}`}>
              {trend}
            </span>
          )}
        </div>
        
        <p className="text-on-surface-variant text-xs font-mono uppercase tracking-widest">{label}</p>
        <h3 className="text-4xl font-bold mt-2 text-on-surface">{value}</h3>

        {chart && (
          <div className="mt-6 h-12 flex items-end gap-1.5">
            {[0.4, 0.7, 0.3, 0.9, 0.6, 0.5].map((h, i) => (
              <motion.div
                key={i}
                initial={{ height: 0 }}
                animate={{ height: `${h * 100}%` }}
                transition={{ duration: 1, delay: i * 0.1 }}
                className={`w-full ${barColors[color]} rounded-sm group-hover:opacity-80 transition-all`}
              />
            ))}
          </div>
        )}

        {progress !== undefined && (
          <div className="mt-8 w-full bg-surface-container-lowest h-2 rounded-full overflow-hidden">
            <motion.div 
              initial={{ width: 0 }}
              animate={{ width: `${progress}%` }}
              transition={{ duration: 1.5, ease: "easeOut" }}
              className={`h-full ${color === 'tertiary' ? 'bg-tertiary' : 'bg-primary'} relative`}
            >
              <div className="absolute inset-0 bg-white/20 animate-pulse" />
            </motion.div>
          </div>
        )}

        {color === 'primary' && label === 'Automation Health' && (
          <div className="grid grid-cols-4 gap-2 mt-6">
            <div className="h-12 bg-primary/10 rounded-lg border border-primary/5" />
            <div className="h-12 bg-primary/20 rounded-lg border border-primary/5" />
            <div className="h-12 bg-primary/40 rounded-lg border border-primary/5" />
            <div className="h-12 bg-primary rounded-lg shadow-lg shadow-primary/20" />
          </div>
        )}
      </div>
      
      <div className={`absolute -right-8 -bottom-8 w-32 h-32 rounded-full blur-3xl opacity-5 group-hover:opacity-10 transition-opacity ${
        color === 'primary' ? 'bg-primary' : color === 'secondary' ? 'bg-secondary' : 'bg-tertiary'
      }`} />
    </motion.div>
  );
}
