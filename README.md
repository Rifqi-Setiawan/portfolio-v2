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

## Cover 3D

Cover berlapis dirender dengan Blender 5.2 LTS, lalu dikemas menjadi WebP:

```sh
COVER_TEXTURES=<folder screenshot> blender -b --factory-startup -P tools/blender/dapur_manis.py -- <folder render>
node scripts/pack-cover.mjs <folder render> dapur-manis
```

Tambahkan `--draft` di akhir perintah pertama untuk render cepat. Perintah kedua mencetak baris `cover` dan `layers` untuk `src/content/projects.ts`, dan gagal kalau file melebihi batas ukuran.

## Tes

```sh
npm test
npx playwright install chromium
npm run e2e
```
