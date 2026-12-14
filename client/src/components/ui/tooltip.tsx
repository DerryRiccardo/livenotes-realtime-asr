import type { ReactNode } from 'react';

import { cn } from '@/lib/utils';

interface TooltipProps {
  label: ReactNode;
  children: ReactNode;
  className?: string;
}

/**
 * Keterangan kecil yang muncul di atas elemen saat di-hover / difokus keyboard.
 * Dibungkus <span> sendiri, jadi tetap muncul walaupun tombol di dalamnya sedang disabled
 * (tombol disabled tidak menerima event hover).
 */
export function Tooltip({ label, children, className }: TooltipProps) {
  return (
    <span className={cn('group/tip relative inline-flex', className)}>
      {children}
      <span
        role="tooltip"
        className="pointer-events-none absolute bottom-full left-1/2 z-40 mb-2 w-max max-w-[220px] -translate-x-1/2 translate-y-1 rounded-lg bg-ink px-2.5 py-1.5 text-center text-[12px] leading-snug text-white opacity-0 shadow-lg transition-all duration-150 group-hover/tip:translate-y-0 group-hover/tip:opacity-100 group-focus-within/tip:translate-y-0 group-focus-within/tip:opacity-100"
      >
        {label}
      </span>
    </span>
  );
}
