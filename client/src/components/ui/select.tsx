import { ChevronDown } from 'lucide-react';
import { forwardRef, type SelectHTMLAttributes } from 'react';

import { cn } from '@/lib/utils';

/** <select> bawaan browser dengan gaya yang disamakan (ringan dan aksesibel). */
export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <div className="relative inline-flex max-w-full">
      <select
        ref={ref}
        className={cn(
          'h-8 max-w-full min-w-0 cursor-pointer appearance-none truncate rounded-lg border border-line bg-surface py-0 pr-8 pl-3 text-[13px] text-ink transition-colors hover:border-faint focus-visible:ring-2 focus-visible:ring-accent/30 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50',
          className
        )}
        {...props}
      >
        {children}
      </select>
      <ChevronDown className="pointer-events-none absolute top-1/2 right-2.5 size-3.5 -translate-y-1/2 text-muted" />
    </div>
  )
);
Select.displayName = 'Select';
