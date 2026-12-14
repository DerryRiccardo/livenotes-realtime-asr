import { cn } from '@/lib/utils';

interface SegmentedProps<T extends string> {
  value: T;
  options: readonly { value: T; label: string }[];
  onChange: (value: T) => void;
  className?: string;
}

/** Pilihan 2-3 opsi bersebelahan, mis. Terfilter / Mentah. */
export function Segmented<T extends string>({ value, options, onChange, className }: SegmentedProps<T>) {
  return (
    <div className={cn('inline-flex rounded-xl bg-subtle p-1', className)} role="radiogroup">
      {options.map((opt) => (
        <button
          key={opt.value}
          type="button"
          role="radio"
          aria-checked={value === opt.value}
          onClick={() => onChange(opt.value)}
          className={cn(
            'h-7 cursor-pointer rounded-lg px-3 text-[13px] font-medium text-muted transition-all',
            value === opt.value ? 'bg-surface text-ink shadow-sm' : 'hover:text-ink'
          )}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
