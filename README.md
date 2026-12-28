# blender-render-arif

Uji render Blender headless di GitHub Actions (repo private).
Scene dibuat prosedural oleh `make_scene.py` di runner — tidak ada aset luar,
tidak ada file pribadi di repo ini.

## Spesifikasi uji

- Resolusi 720x1280 (vertikal), 48 frame, 24 fps (2 detik)
- Cycles CPU, samples 16, denoiser OpenImageDenoise
- Matrix 4 job paralel, tiap job 12 frame, hasil digabung jadi MP4 H.264
- Job terpisah mencoba Eevee 1 frame (boleh gagal; runner tanpa GPU)
- Blender 4.5.15 LTS pin dari download.blender.org, checksum SHA-256
  diverifikasi, di-cache dengan actions/cache

## Cara menjalankan

1. Tab **Actions** → workflow **render-blender-test** → **Run workflow**.
2. Tunggu job `merge` selesai.
3. Unduh artefak **blender-test-mp4** (MP4 + kontak frame + timing).
   Artefak frame per shard ada di **frames-shard-1..4**.

## Render scene .blend asli berikutnya

1. Taruh file `.blend` + tekstur yang dipaketkan (File → External Data →
   Pack Resources di Blender) ke repo ini, atau unggah sebagai artefak
   dari workflow lain.
2. Ganti langkah "Buat scene prosedural" di
   `.github/workflows/render.yml` menjadi memakai file `.blend` itu,
   dan sesuaikan rentang frame matrix dengan total frame scene.
3. Jaga resolusi/samples: runner GitHub CPU-only, tanpa GPU.
   Cycles CPU cocok untuk scene ringan-sedang; Eevee butuh GPU/OpenGL
   dan tidak dijamin jalan di runner.

## Batas

- Kuota Actions repo private terbatas (menit per bulan sesuai paket akun);
  matrix paralel mempercepat wall time tetapi total menit job tetap terhitung.
- Job dibatasi timeout; artefak disimpan 14 hari.
- Scene berat realistis (Cycles samples tinggi, resolusi besar, ratusan
  frame) tetap wilayah GPU/render farm, bukan runner CPU gratis.
