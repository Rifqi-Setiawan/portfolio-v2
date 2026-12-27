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

## Hero 3D

Orang dan kursi dipotong dari foto asli, ruangannya dirender dengan Blender dari sudut kamera foto itu:

```sh
python tools/hero/cutout.py tools/hero/source/photo.webp tools/hero/source/depth.webp <folder potongan> tools/hero/touch-up.json
blender -b --factory-startup -P tools/blender/hero_room.py -- <folder render>
node scripts/pack-hero.mjs <folder potongan> <folder render> tools/hero/source/depth.webp
```

`touch-up.json` berisi garis sol sepatu dan ujung kaki kursi, yang tidak terbaca dari depth map. Untuk foto baru, ganti isi `tools/hero/source`, gambar ulang garis itu, lalu cocokkan kamera dan posisi badan bayangan di `hero_room.py`. Kecocokan kedalaman kaki dan lantai diatur oleh konstanta di `pack-hero.mjs`.

### Zoom ke About

Zoom dari hero berakhir di gambar yang sama dengan awal About: potret tajam yang ditempatkan di ruangan yang sama, dirender dari dekat. Selama kamera maju, detail potret itu sudah dipakai di hero, jadi tidak ada pergantian foto.

```sh
python tools/hero/cutout.py tools/about/source/photo.webp tools/about/source/depth.webp <folder potongan> --portrait
blender -b --factory-startup -P tools/blender/hero_room.py -- <folder render> --close
node scripts/pack-about.mjs <folder potongan> <folder render> tools/about/source/depth.webp 1.00368 -.00132 -.00096
node scripts/scene-revisions.mjs
```

Tiga angka terakhir menggeser potret supaya tepat menutupi wajah di hero. Kalau potret dipotong dari foto yang sama dengan hero, angkanya tidak perlu. `e2e/zoom.spec.ts` gagal kalau keduanya tidak sejajar. Jalankan `scene-revisions.mjs` setiap kali isi `public/scenes` berubah.

## Tes

```sh
npm test
npx playwright install chromium
npm run e2e
```
