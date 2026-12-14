import { cn } from '@/lib/utils';

/** Animasi batang gelombang kecil di dock. Diam (rata) saat tidak merekam.
 *  Ini indikator status saja, BUKAN level suara sungguhan. */
export default function LiveBars({ active }: { active: boolean }) {
  return (
    <span className="flex h-4 items-center gap-[3px]" aria-hidden>
      {[0, 0.15, 0.3, 0.45, 0.6].map((delay) => (
        <span
          key={delay}
          className={cn('h-full w-[3px] origin-center rounded-full', active ? 'animate-bar bg-rec' : 'scale-y-[0.3] bg-faint')}
          style={active ? { animationDelay: `${delay}s` } : undefined}
        />
      ))}
    </span>
  );
}
