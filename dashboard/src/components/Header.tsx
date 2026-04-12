import { Search, Bell } from "lucide-react";

interface HeaderProps {
  searchTerm: string;
  setSearchTerm: (val: string) => void;
  onRunIngestion: () => void;
}

export default function Header({ searchTerm, setSearchTerm, onRunIngestion }: HeaderProps) {
  return (
    <header className="sticky top-0 w-full z-50 bg-surface/80 backdrop-blur-xl flex justify-between items-center px-10 h-16 border-b border-outline-variant/5">
      <div className="flex items-center gap-6">
        <div className="flex items-center bg-surface-container-lowest px-4 py-2 rounded-lg border border-outline-variant/20 w-[480px] group hover:border-primary/40 transition-colors">
          <Search className="text-on-surface-variant w-4 h-4 mr-2" />
          <input 
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="bg-transparent border-none focus:outline-none text-xs w-full font-mono text-on-surface placeholder:text-on-surface-variant/50" 
            placeholder="Execute system search..." 
            type="text"
          />
          <span className="text-[10px] font-mono text-outline-variant border border-outline-variant/30 px-1.5 py-0.5 rounded ml-2 uppercase">CMD+K</span>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2 px-3 py-1 rounded bg-primary/10 border border-primary/20">
          <div className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
          <span className="text-[10px] font-mono text-primary uppercase">Sync: 14ms</span>
        </div>
        
        <button className="p-2 text-on-surface-variant hover:bg-surface-container-highest hover:text-primary transition-all duration-200 rounded-lg">
          <Bell size={20} />
        </button>

        <div className="h-8 w-8 rounded-full bg-gradient-to-br from-primary to-secondary p-[1px]">
          <div className="h-full w-full rounded-full bg-surface-container-high flex items-center justify-center">
            <span className="text-[10px] font-bold text-primary uppercase">AA</span>
          </div>
        </div>
      </div>
    </header>
  );
}
