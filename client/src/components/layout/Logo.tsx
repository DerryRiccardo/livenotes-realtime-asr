/** Logo: empat batang gelombang suara + nama aplikasi (serif, seperti judul halaman). */
export default function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <svg viewBox="0 0 20 20" className="size-5" aria-hidden>
        <g stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <path d="M3 8v4" />
          <path d="M7.5 4v12" />
          <path d="M12 7v6" />
          <path d="M16.5 9v2" />
        </g>
      </svg>
      <span className="font-serif text-[19px] font-semibold tracking-tight">LiveNotes</span>
    </div>
  );
}
