import type { ReactNode } from 'react';

/** Kartu satu kelompok pengaturan (mis. "Sumber audio"). */
export function SettingsSection({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  return (
    <section className="rounded-2xl border border-line bg-surface shadow-card">
      <header className="border-b border-line px-5 py-5 sm:px-6">
        <h2 className="font-serif text-[22px] leading-tight font-semibold tracking-tight">{title}</h2>
        <p className="mt-1 text-[13px] text-muted">{description}</p>
      </header>
      <div className="divide-y divide-line">{children}</div>
    </section>
  );
}

/** Satu baris: label + keterangan di kiri, kontrol di kanan (bertumpuk di layar sempit). */
export function SettingRow({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <div className="grid gap-3 px-5 py-4 sm:grid-cols-[1fr_minmax(0,280px)] sm:items-center sm:gap-6 sm:px-6">
      <div className="min-w-0">
        <p className="text-sm font-medium">{label}</p>
        {hint && <p className="mt-0.5 text-[13px] text-muted">{hint}</p>}
      </div>
      <div className="flex min-w-0 sm:justify-end">{children}</div>
    </div>
  );
}
