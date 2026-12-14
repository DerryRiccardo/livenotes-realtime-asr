import { Cpu } from 'lucide-react';
import { Link, NavLink } from 'react-router-dom';

import { cn } from '@/lib/utils';

import Logo from './Logo';

interface NavbarProps {
  model: string | null;
  disconnected: boolean;
}

export default function Navbar({ model, disconnected }: NavbarProps) {
  return (
    <header className="sticky top-0 z-20 border-b border-line/70 bg-canvas/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-3 sm:gap-6">
          <Link to="/" aria-label="LiveNotes">
            <Logo />
          </Link>
          <nav className="flex items-center gap-1 text-[13px]">
            <NavItem to="/">Sesi</NavItem>
            <NavItem to="/pengaturan">Pengaturan</NavItem>
          </nav>
        </div>
        <div className="flex items-center gap-3 text-[13px] text-muted">
          {model && (
            <span className="hidden items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1 sm:inline-flex">
              <Cpu className="size-3.5" />
              {model}
            </span>
          )}
          {/* Hanya muncul kalau server lokal mati / tertutup, supaya pengguna tahu kenapa tombol tidak jalan */}
          {disconnected && (
            <span className="inline-flex items-center gap-1.5 rounded-lg bg-rec/10 px-2.5 py-1 text-rec">
              <span className="size-1.5 rounded-full bg-rec" />
              <span className="hidden sm:inline">Server terputus</span>
            </span>
          )}
        </div>
      </div>
    </header>
  );
}

function NavItem({ to, children }: { to: string; children: string }) {
  return (
    <NavLink
      to={to}
      end
      className={({ isActive }) =>
        cn('rounded-lg px-2.5 py-1 transition-colors', isActive ? 'bg-subtle text-ink' : 'text-muted hover:text-ink')
      }
    >
      {children}
    </NavLink>
  );
}
