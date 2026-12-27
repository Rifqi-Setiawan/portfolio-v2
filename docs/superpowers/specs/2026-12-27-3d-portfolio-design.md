# Desain: portfolio 3D (opsi B)

27 Desember 2026. Status: menunggu persetujuan Rifqi.

## Tujuan
Membuat portfolio.rifqisetiawan.my.id terasa 3D seperti pivenilya.com, terutama aset Rifqi yang duduk, cover project, dan transisi antar-project. Prioritas pertama visual. Situs harus tetap ringan dan accessible.

**Termasuk:** hero, About, 7 cover project, transisi buka/tutup/pindah project, galeri project.
**Tidak termasuk:** video apa pun, perubahan isi teks, halaman Contacts, avatar 3D yang bisa diputar bebas.
**Dianggap gagal kalau:** wajah Rifqi berubah atau terlihat palsu, teks di layar project tidak terbaca, atau situs terasa patah-patah.

## Pilihan yang dibandingkan
| Pilihan | Kelebihan | Kekurangan |
|---|---|---|
| A. Foto berlapis + depth | Paling cepat, wajah asli | Cover lama tidak punya depth yang akurat |
| **B. A + scene dari Blender (dipilih Rifqi)** | Depth akurat, cahaya seragam, bisa dirender ulang | Ruangan dan 7 cover harus dibangun |
| C. Avatar 3D penuh | Bisa diputar bebas | Berat dan wajah gampang terlihat palsu |

Blender dipakai untuk membuat gambar dan depth map. Yang dikirim ke browser tetap gambar WebP, bukan model 3D.

## Hero: Rifqi duduk
Tiga lapis dengan jarak berbeda:

    [depan]    daun dan tepi kusen, buram, bergerak paling jauh
    [tengah]   Rifqi + kursi, dari foto asli, nyaris diam
    [belakang] ruangan dari Blender: jendela, tanaman, meja kerja, lampu, rak

- Suasana sekarang dipertahankan: sore, cahaya hangat dari jendela kiri, meja kerja di kanan. Ruangannya diisi supaya ada kedalaman, dengan tata letak sendiri, bukan salinan ruangan Piven.
- Arah dan warna cahaya Blender dicocokkan dengan foto. Bayangan Rifqi di lantai dibuat dari model tubuh kasar yang tidak ikut terlihat.
- Wajah menjadi titik poros. Saat kursor bergeser dari kiri ke kanan, latar bergeser 20-28 px di layar 1536 px, wajah maksimal 3 px. Pembanding hasil ukur: referensi sekitar 25 px, situs sekarang 0 px.
- Rifqi dan kursi dipotong dari foto di laptop (model pemisah latar lokal, tepi rambut dan kaki kursi dirapikan manual). Foto tidak dikirim ke layanan luar.
- Depth tubuh dihitung dengan model depth lokal, lalu disamakan skalanya dengan depth ruangan dari Blender. Keduanya digabung menjadi satu depth map untuk titik-titik.
- Kalau foto baru belum ada, foto yang sekarang (2400 x 1351) dipakai sebagai isian sementara. Foto baru masuk lewat proses yang sama, tanpa mengubah kode.
- Efek titik-titik saat kursor lewat tetap ada dan mengikuti bentuk yang baru.

## About: potret
- Depth map dibuat ulang. Hidung paling dekat, lalu pipi, lalu telinga. Kacamata punya relief sendiri. Bahu tidak boleh lebih dekat daripada wajah.
- Mata, hidung, dan mulut harus dikenali di sisi titik-titik.
- Foto minimal 2400 px lebarnya.

## Cover project
Semua memakai kamera dan kualitas cahaya yang sama supaya terlihat satu seri. Layar diisi screenshot asli.

| Project | Scene | Bahan layar |
|---|---|---|
| Dapur Manis | Meja kayu dapur, toples kue, laptop + HP | Ada |
| TIG Recruitment | Meja kantor sore, kopi, tumpukan CV, laptop | Ada |
| TribunPass | Tribun stadion malam, lampu sorot, laptop + HP | Ada |
| WellMom | Studio terakota, tensimeter, HP + laptop | Perlu screenshot asli |
| SmokeGuard | Pos SPBU sore, kamera CCTV, HP | Perlu screenshot asli |
| Tel-U Cup | Lapangan indoor, bola dan piala, laptop + HP | Beranda dipotong dari mockup lama kalau tidak ada aslinya |
| Agentic AI KMS | Rumah kaca, tanaman cabai, laptop | Dipotong dari mockup lama kalau tidak ada aslinya |

Tiap cover dirender dua lapis: gambar jadi, dan ruangan yang sama tanpa perangkatnya. Dengan satu depth map saja, tepi laptop dan HP belepotan begitu gesernya terasa, karena tidak ada gambar di baliknya.

SPBU, stadion, dan ruangan lain dibuat generik, tanpa merek atau lokasi nyata.

## Gerak dan transisi
| Momen | Perilaku |
|---|---|
| Diam di galeri utama | Kartu tengah merespons kursor, perangkat terasa di depan latar |
| Geser galeri | Kartu melengkung seperti sekarang, dengan sedikit pemisahan warna di tepi layar |
| Buka project | Kartu melengkung menjadi lurus, kamera masuk, lalu panel teks muncul |
| Tutup project | Kebalikannya, kembali ke kartu yang sama |
| Pindah project | Bergeser seperti rol film sesuai arah prev/next, menggantikan fade |
| Scroll gambar project | Gambar melengkung tipis mengikuti kecepatan scroll, lurus lagi saat berhenti |

Diagram dan teks tidak pernah dilengkungkan. Durasi transisi yang ada tidak diperpanjang.

## Batas berat
| Hal | Sekarang | Batas |
|---|---|---|
| Muatan awal halaman utama | 3,6 MB | 2 MB |
| Lapisan hero (warna + depth) | 0,21 MB | 0,55 MB |
| Satu cover 1200 px | 38-709 KB | 90 KB |
| Lapisan satu cover (ruangan tanpa perangkat + depth) | belum ada | 35 KB + 20 KB |
| Tambahan JavaScript (terkompresi) | - | 15 KB |

- Tiga cover terdekat dimuat dulu, sisanya setelah halaman siap.
- Penurunan kualitas otomatis yang sudah ada tetap dipakai. Kalau perangkat lambat, efek tepi dan lengkungan mati lebih dulu, parallax terakhir.
- HP memakai gambar lebih kecil dan dua lapis hero. Tanpa sensor gerak, jadi tidak ada permintaan izin.

## Accessibility
- Reduced motion: tanpa parallax dan lengkungan, transisi menjadi fade.
- Tanpa WebGL atau JavaScript: gambar jadi dan semua teks tetap tampil.
- Navigasi keyboard, posisi fokus, tombol Escape, dan alt text tetap berfungsi.
- Kontras teks di atas hero baru minimal 4,5:1 (3:1 untuk judul besar).

## Tempat kerja
- **Source:** `/srv/projects/portfolio-v2` di myvps, branch `feat/3d-portfolio`. Hasil build-nya sudah terbukti identik dengan versi live.
- **Blender 5.2.6 LTS:** `D:\Blender`, file scene di `D:\Blender\projects\portfolio-3d`. Render berjalan di RTX 3050. Render mentah tidak disalin ke VPS karena disk VPS tinggal 3,1 GB.
- **Build:** memakai Node 24, karena Node bawaan VPS (18) terlalu lama untuk alat tes project ini.
- **Preview:** v3.rifqisetiawan.my.id. Domain ini publik dan sekarang masih berisi versi lama (dengan PartPilot, TechHiring, dan National Food Lakehouse). Isinya diganti preview, versi lamanya disimpan. Preview diberi tanda noindex. Domain utama baru diubah setelah Rifqi setuju, dan rilis lama tetap tersimpan untuk rollback.

## Urutan
1. Alur kerja depth + satu cover final (Dapur Manis) sebagai patokan gaya. **Rifqi cek.**
2. Ruangan hero dan tiga lapis parallax. **Rifqi cek.**
3. About dengan depth baru.
4. Enam cover lain.
5. Transisi dan galeri.
6. Tes berat, performa, accessibility, desktop dan HP, lalu preview. **Rifqi setuju, baru deploy.**

Langkah 1, 4, dan 5 tidak menunggu foto. Langkah 2 bisa dimulai dengan foto yang sekarang.

## Bahan dari Rifqi
1. **Foto duduk seluruh badan**, resolusi asli, kepala sampai sepatu masuk frame, cahaya dari kiri.
2. **Foto wajah dari depan**, resolusi asli, dahi sampai bahu, cahaya hangat dari samping, tanpa filter.
3. Screenshot asli WellMom dan SmokeGuard. Tel-U Cup dan Agentic AI KMS kalau ada.

Wajah dari foto 2 dipakai di About. Wajah itu tidak ditempel ke badan di foto lain, jadi kalau Rifqi mau tampilan baru di hero, foto 1 harus baru juga. Wajah, badan, dan pose tidak diubah. Yang diganti hanya latarnya.

## Cara mengecek hasil
- 102 unit test yang ada tetap lolos, begitu juga tes browser. Tes browser dijalankan dulu sebelum ada perubahan, supaya kegagalan lama tidak tercampur dengan yang baru.
- Tes baru: pergeseran lapisan hero, mode reduced motion, fallback tanpa WebGL, dan batas ukuran file.
- Perbandingan screenshot sebelum/sesudah di 1536 px dan 390 px.

## Keputusan gue yang bisa lo koreksi
- Suasana sore yang hangat dipertahankan, bukan diganti.
- Preview memakai domain v3 dan menggantikan versi lama di sana.
- Lengkungan hanya untuk gambar, tidak untuk diagram.
- Di HP tidak memakai sensor gerak.
