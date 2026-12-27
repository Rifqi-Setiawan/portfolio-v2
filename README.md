# portfolio-v2

Portfolio Muhammad Rifqi Setiawan. Situs ini menampilkan tujuh studi kasus, galeri proyek, dan potret interaktif yang dibangun dengan TypeScript, Three.js, GSAP, dan Vite.

[Lihat portfolio](https://portfolio.rifqisetiawan.my.id/)

## Menjalankan secara lokal

```sh
npm ci
npm run dev
```

## Build produksi

```sh
npm run build -- --mode live
npm run preview
```

Build menghasilkan situs statis di `dist/`. Mode `live` memakai domain produksi untuk URL kanonis dan metadata berbagi.

## Konten dan aset

Edit deskripsi proyek dan profil di `src/content/`. Gambar proyek dan diagram ada di `public/media/`. Potret dan peta kedalaman yang digunakan Three.js ada di `public/scenes/`. Lisensi font Plus Jakarta Sans disertakan di `public/fonts/OFL.txt`.

Gambar yang muncul saat link dibagikan (`public/og.jpg`) dibuat dari foto hero dengan `node scripts/pack-og.mjs`.

## Cover 3D

Cover berlapis dirender dengan Blender 5.2 LTS, lalu dikemas menjadi WebP:

```sh
COVER_TEXTURES=tools/blender/textures blender -b --factory-startup -P tools/blender/dapur_manis.py -- <folder render>
node scripts/pack-cover.mjs <folder render> dapur-manis
```

Tiap project punya scene sendiri di `tools/blender/`, dengan nama file sesuai slug-nya. Screenshot untuk layarnya ada di `tools/blender/textures/`; data pasien di dasbor WellMom sengaja disamarkan.

Tambahkan `--draft` di akhir perintah pertama untuk render cepat. Perintah kedua mencetak baris `cover` dan `layers` untuk `src/content/projects.ts`, dan gagal kalau file melebihi batas ukuran.

## Hero 3D

Orang dan kursi dipotong dari `tools/hero/source/photo.webp`, ruangannya dirender dengan Blender dari sudut kamera foto itu. Hero dan About memakai potongan yang sama.

```sh
python tools/hero/cutout.py tools/hero/source/photo.webp tools/hero/source/depth.webp <folder potongan> tools/hero/touch-up.json --plain
blender -b --factory-startup -P tools/blender/hero_room.py -- <folder render>
blender -b --factory-startup -P tools/blender/hero_room.py -- <folder render> --close
node scripts/pack-hero.mjs <folder potongan> <folder render> tools/hero/source/depth.webp
node scripts/pack-about.mjs <folder potongan> <folder render> tools/about/source/depth.webp 1.0013 -.00162 -.00074
node scripts/scene-revisions.mjs
```

Zoom dari hero berakhir di gambar yang sama dengan awal About: wajah dari foto beresolusi penuh, di ruangan yang sama yang dirender dari dekat. Selama kamera maju, detail itu sudah dipakai di hero, jadi tidak ada pergantian foto. `e2e/zoom.spec.ts` gagal kalau keduanya tidak sejajar.

**Foto baru dengan pose yang sama:** latar polos, lalu sejajarkan dengan foto sekarang memakai `python tools/hero/align.py <foto baru> <foto sekarang> <person.png sekarang> <hasil>`. Ukuran, posisi, dan warna cahayanya mengikuti foto sekarang; wajahnya tidak diubah. Setelah itu periksa garis sepatu di `touch-up.json`. Tiga angka di `pack-about.mjs` hanya menggeser peta kedalaman wajah.

**Pose lain** butuh peta kedalaman baru, garis sepatu baru, serta kamera dan badan bayangan yang dicocokkan ulang di `hero_room.py`. Kecocokan kedalaman kaki dan lantai diatur oleh konstanta di `pack-hero.mjs`.

Jalankan `scene-revisions.mjs` setiap kali isi `public/scenes` berubah.

## Tes

```sh
npm test
npx playwright install chromium
npm run e2e
```
