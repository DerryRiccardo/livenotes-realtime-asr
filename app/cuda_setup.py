"""
Bantu CTranslate2 (mesin di balik faster-whisper) menemukan DLL CUDA di Windows.

Kenapa perlu?
  faster-whisper di GPU butuh cuBLAS dan cuDNN 9 untuk CUDA 12. Daripada menyuruh
  pengguna memasang CUDA Toolkit (besar dan rawan beda versi), kita pasang DLL-nya
  lewat pip (paket nvidia-cublas-cu12 dan nvidia-cudnn-cu12). Paket itu menaruh DLL
  di folder site-packages/nvidia/<nama>/bin, yang TIDAK otomatis dicari Windows.
  Fungsi di bawah menambahkan folder-folder itu ke daftar pencarian DLL.

Harus dipanggil SEBELUM `import faster_whisper` / membuat WhisperModel.
Diadaptasi dari setup_cuda_dlls() di ../LiveNotes_UjiCepat/uji_cepat.py.
"""

import importlib
import os


def setup_cuda_dlls() -> list[str]:
    """Daftarkan folder bin DLL CUDA dari paket pip nvidia-*. Mengembalikan folder yang ditambahkan."""
    added = []
    if os.name != "nt":  # aplikasi ini khusus Windows; di OS lain tidak melakukan apa-apa
        return added
    for mod in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_runtime"):
        try:
            m = importlib.import_module(mod)
        except ImportError:
            continue  # paket belum terpasang -> nanti GPU gagal dan kita jatuh ke CPU
        # nvidia.* adalah "namespace package", jadi lokasinya ada di __path__, bukan __file__
        for base in list(m.__path__):
            bindir = os.path.join(base, "bin")
            if os.path.isdir(bindir):
                os.add_dll_directory(bindir)
                # Sebagian DLL memuat DLL lain lewat PATH, jadi tambahkan juga ke PATH
                os.environ["PATH"] = bindir + os.pathsep + os.environ.get("PATH", "")
                added.append(bindir)
    return added
