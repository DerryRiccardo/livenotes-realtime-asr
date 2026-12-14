import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="py-24 text-center">
      <h1 className="font-serif text-3xl">Halaman tidak ditemukan</h1>
      <Link to="/" className="mt-4 inline-block text-sm text-accent hover:underline">
        Kembali ke sesi
      </Link>
    </div>
  );
}
