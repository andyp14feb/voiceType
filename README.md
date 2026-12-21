# VoiceType

Pengganti keyboard berbasis suara untuk Windows. Jalan di system tray (tidak
ada window yang mengganggu), tekan hotkey atau tahan tombol untuk mulai
bicara, dan apa yang kamu ucapkan langsung diketik ke aplikasi yang sedang
aktif (Notepad, Word, browser, chat, dll) — teks muncul bertahap sambil kamu
masih bicara, tidak perlu menunggu sampai selesai.

Ucapkan **"HH Enter"** di mana saja dalam kalimat untuk menekan Enter /
ganti baris. Kata kode lain (titik, koma, dll) bisa diatur lewat Settings
atau di `config.yaml`.

---

## Latar belakang

Aplikasi ini lahir dari kebutuhan pribadi. Diskusi panjang dengan AI
biasanya ditemani fitur voice mode di ChatGPT, Claude, atau Gemini — tapi
fitur itu umumnya hanya tersedia di web/app interface. Saat mengakses
Linux lewat remote SSH, aplikasi terminal yang dipakai tidak punya
dukungan native untuk input suara, sehingga opsi voice mode itu praktis
tidak tersedia di sana.

Kebutuhan lainnya: saat harus menuliskan instruksi yang cukup panjang ke
AI — baik lewat Notepad, Notepad++, maupun di dalam VS Code — mengetik
manual terasa kurang efisien dibanding langsung bicara. Dari situ
muncul kebutuhan akan alat voice-to-text yang bisa dipakai di aplikasi
apa saja, tidak terbatas pada satu antarmuka AI tertentu.

VoiceType dibangun untuk menjawab kebutuhan itu. Setelah jadi dan
terasa cukup berguna untuk pemakaian sehari-hari, repo ini dibagikan
secara terbuka dengan harapan juga bermanfaat bagi orang lain dengan
kebutuhan serupa.

---

## A. Cara Install

### Opsi 0 — Pakai installer `.exe` (paling praktis untuk dibagikan)

Kalau kamu punya `VoiceType-Setup.exe` (hasil `.\build_installer.ps1`, lihat
bagian "Build installer sendiri" di bawah):

1. Double-click `VoiceType-Setup.exe`, ikuti wizard-nya.
2. Centang "Buat shortcut di Desktop" dan/atau "Jalankan otomatis saat
   Windows start" kalau mau.
3. Setelah selesai, edit `config.yaml` di folder install (klik kanan
   shortcut → Open file location) untuk isi `groq_api_key` (lihat bagian
   B), lalu jalankan VoiceType dari Start Menu/Desktop.

Tidak perlu admin/UAC — terinstall ke folder user sendiri.

### Opsi 1 — Pakai `.exe` jadi tanpa installer

Kalau kamu sudah punya folder hasil build (`dist\VoiceType\`) atau menerima
folder itu dari orang lain:

1. Pastikan folder `dist\VoiceType\` berisi `VoiceType.exe` **dan**
   `config.yaml` di sebelahnya.
2. Edit `config.yaml` dengan Notepad, isi `groq_api_key` kalau mau pakai
   engine cloud (lihat bagian B).
3. Double-click `VoiceType.exe`. Tidak ada window yang muncul — cek system
   tray (pojok kanan bawah, dekat jam) untuk ikon mic VoiceType.
4. (Opsional) Supaya jalan otomatis setiap kali Windows start: buat
   shortcut ke `VoiceType.exe`, lalu letakkan shortcut itu di folder
   Startup. Cara cepat: tekan `Win+R`, ketik `shell:startup`, Enter — lalu
   paste shortcut-nya di situ.

### Opsi 2 — Jalankan dari source code (untuk development / edit kode)

```powershell
cd D:\__KALICODE\voiceType
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy config_sample.yaml config.yaml
```

`config.yaml` berisi API key kamu dan **tidak** ikut di-commit ke git
(sudah masuk `.gitignore`). Selalu edit `config.yaml`, bukan
`config_sample.yaml`.

Lalu jalankan:

```powershell
venv\Scripts\activate
python main.py
```

### Build ulang `.exe` sendiri (kalau ubah kode)

```powershell
venv\Scripts\activate
.\build.ps1
```

Hasilnya di `dist\VoiceType\VoiceType.exe`, sudah lengkap dengan
`config.yaml` di sebelahnya. Folder ini (±400MB, karena membundel Whisper
offline) bisa dipindah atau di-zip ke komputer lain.

### Build installer sendiri (`VoiceType-Setup.exe`)

Supaya lebih praktis dibagikan (satu file `.exe`, ada wizard install,
shortcut Desktop/Start Menu, opsi auto-start):

```powershell
venv\Scripts\activate
.\build_installer.ps1
```

Script ini otomatis: install Inno Setup lewat `winget` kalau belum ada,
jalankan `build.ps1` untuk membuat `dist\VoiceType\`, lalu bungkus
jadi `dist_installer\VoiceType-Setup.exe`. Kalau `dist\VoiceType\` sudah
up to date dan hanya mau build ulang installer-nya saja, pakai
`.\build_installer.ps1 -SkipAppBuild`.

---

## B. Pilih Engine (mesin pengenal suara)

Bisa diganti kapan saja lewat tray menu (klik kanan ikon → **Engine**)
tanpa perlu restart aplikasi:

| Engine              | Jalan di         | Kecepatan          | Kebutuhan                        |
|---------------------|------------------|--------------------|-----------------------------------|
| `whisper_small`     | Offline (PC)     | Sedang             | Gratis, download model ±150MB sekali |
| `whisper_medium`    | Offline (PC)     | Lebih akurat, berat | Gratis, ±1.5GB, **butuh RAM besar** — hindari kalau RAM free < 4GB |
| `whisper_large_gpu` | Offline (GPU NVIDIA) | **Paling akurat, cepat kalau ada GPU** | Gratis, ±1.5GB, **butuh GPU NVIDIA + CUDA/cuDNN** |
| `groq`              | Cloud            | **Paling cepat & akurat** | Gratis (ada limit harian), butuh internet + API key |
| `openai`            | Cloud            | Cepat & akurat | Berbayar (tidak ada free tier), butuh internet + API key |

**Rekomendasi:** pakai `groq` kalau ada internet — jauh lebih cepat dan
lebih akurat untuk Bahasa Indonesia dibanding model offline di PC biasa.
Kalau tidak mau bergantung pada cloud dan PC-nya punya GPU NVIDIA, pakai
`whisper_large_gpu` — akurasinya mendekati `groq` tanpa kirim audio keluar PC.

**Soal `whisper_large_gpu` (GPU NVIDIA):**
- Butuh driver NVIDIA + CUDA 12 dan cuDNN 9 yang terlihat oleh Python
  (lewat CUDA Toolkit yang terpasang di sistem, atau cukup
  `pip install nvidia-cublas-cu12 nvidia-cudnn-cu9` di `venv` kalau tidak mau
  install CUDA Toolkit penuh).
- Model `large-v3-turbo` (±1.5GB) didownload otomatis sekali saat pertama kali
  engine ini dipakai (lewat `faster-whisper`/Hugging Face, sama seperti
  `whisper_small`/`whisper_medium`).
- GPU VRAM kecil (misal laptop dengan GPU 2GB seperti GeForce MX-series)?
  Set `whisper_gpu_compute_type: int8_float16` di `config.yaml` (default-nya
  `float16`, butuh VRAM lebih besar) - lebih hemat VRAM, akurasi sedikit turun.
- Kalau GPU/CUDA tidak terdeteksi atau gagal dimuat, VoiceType otomatis
  fallback ke `whisper_small` (lihat bagian "Ketahanan engine" di bawah) -
  cek `logs/app.log` (tray → **Lihat log...**) untuk pesan error detailnya.

Cara dapat API key Groq (gratis):
1. Klik kanan ikon tray → **Settings...**
2. Klik tombol **"Get my API key"** — akan membuka halaman
   console.groq.com/keys di browser.
3. Login/daftar gratis, buat key baru, copy.
4. Paste ke field **Groq API key** di Settings, klik **Save**.

Engine `openai` dipakai lewat field **OpenAI API key** di Settings yang
sama (ambil di platform.openai.com/api-keys) — berguna sebagai
pembanding kualitas atau kalau Groq sedang bermasalah.

---

## C. Cara Pakai

### 1. Kontrol mulai/berhenti bicara

Ada dua cara, bisa dipakai bergantian:

- **Toggle** — tekan hotkey (default **Ctrl+Alt+V**) untuk **mulai**,
  tekan **lagi** untuk **berhenti**.
- **Hold / walkie-talkie** — **tahan** tombol tertentu (default: tombol
  **Pause**, atau **klik tengah mouse**) selama bicara, **lepas** untuk
  berhenti.

Icon tray berubah saat sesi sedang aktif (sedang mendengarkan).

### 2. Ketik lewat suara

1. Klik di field/aplikasi tempat kamu mau mengetik (Notepad, Word, chat).
2. Mulai sesi (toggle atau tahan tombol hold).
3. Bicara seperti biasa. Tiap kali kamu berhenti sejenak (~0.5 detik),
   bagian kalimat itu langsung diketik — lanjutkan bicara kalimat
   berikutnya tanpa menunggu.
4. Berhenti sesi (toggle lagi, atau lepas tombol hold).

### 3. Kata kode suara (voice commands)

Ucapkan di mana saja dalam kalimat:

| Ucapkan           | Hasil                        |
|--------------------|-------------------------------|
| `eo`               | Enter / ganti baris           |
| `hh enter` / `hh ganti baris` / `hh baris baru` | Enter |
| `hh titik`         | `.`                            |
| `hh koma`          | `,`                            |
| `hh tanda tanya`   | `?`                            |
| `hh tanda seru` / `hh seru` | `!`                   |
| `hh spasi`         | Space                          |
| `hh mundur` / `hh backspace` | Backspace            |
| `hh hapus kata`    | Ctrl+Backspace (hapus 1 kata)  |
| `hh tab`           | Tab                            |

Contoh: *"halo dunia hh enter"* → mengetik "halo dunia" lalu menekan Enter.

Daftar ini bisa diedit lewat Settings (tombol Tambah/Edit/Hapus) atau
langsung di `config.yaml` bagian `voice_commands`. Pencocokan tidak peka
huruf besar/kecil, dan tahan terhadap beberapa kebiasaan hasil transkripsi
ASR: inisial bertitik ("E.O." dibaca sebagai "EO"), spasi ganda, dan kata
kode 2-kata yang kebetulan terpotong jadi dua chunk streaming berbeda
(misal "hh" di akhir chunk, "enter" di chunk berikutnya — tetap terdeteksi
sebagai satu kata kode).

### 4. Fitur dikte otomatis

Beberapa pembersihan diterapkan otomatis sebelum teks diketik. Semuanya
bisa diatur dari jendela **Settings** (tray -> Settings), tidak perlu
edit `config.yaml` manual:

- **Enter otomatis tiap mulai bicara baru** — setiap kali kamu mulai
  sesi bicara baru (tekan hotkey lagi, atau tahan push-to-talk lagi),
  VoiceType menekan Enter dulu sebelum mengetik, supaya tiap sesi jadi
  baris baru. Matikan kalau mau sesi-sesi berikutnya menyambung di baris
  yang sama (`newline_between_sessions: false`).
- **Auto-kapitalisasi** — huruf pertama tiap kalimat baru (setelah titik,
  tanda seru, tanda tanya, atau Enter) otomatis besar. Selalu aktif,
  tidak ada opsi untuk mematikannya.
- **Hapus kata gagap** — kata yang tidak sengaja terucap 2x berturut-turut
  ("saya saya mau") otomatis jadi satu ("saya mau"). Matikan lewat
  `remove_stutter_words: false`.
- **Konversi angka** — angka yang diucapkan jadi digit, termasuk format
  rupiah: *"dua ribu dua puluh lima"* → `2025`, *"lima ribu rupiah"* →
  `Rp5.000`. Matikan lewat `convert_number_words: false`.

### 5. Floating window indikator mic

Saat sesi aktif ("Mendengarkan"), muncul jendela kecil melayang di pojok
kanan bawah menampilkan level mic secara real-time (bar hijau = cukup,
merah = melewati ambang deteksi, garis oranye = `vad_threshold`). Berguna
untuk cek langsung apakah mic menangkap suara dengan baik, tanpa menunggu
hasil transkripsi. Matikan dengan `show_gain_window: false`.

### 6. Undo & auto-stop

- **Undo hotkey** (default **Ctrl+Alt+Z**) — menghapus persis apa yang
  diketik oleh chunk transkripsi terakhir. Hanya 1 level undo (chunk
  sebelum itu tidak bisa di-undo lagi).
- **Auto-stop idle** — kalau mode toggle dibiarkan aktif tanpa ada suara
  terdeteksi selama `idle_timeout_seconds` (default 60 detik), sesi
  berhenti otomatis. Mode hold/mouse tidak perlu ini karena berhenti saat
  tombol dilepas.

### 7. Statistik & log

- Klik kanan ikon tray → **Statistik hari ini...** untuk lihat jumlah
  chunk diproses, karakter diketik, berapa kali fallback engine terjadi,
  dan berapa kali undo dipakai (disimpan di `stats.json`, per hari).
- Setiap hasil transkripsi juga ditulis ke `logs/transcript.log` (bisa
  dimatikan dengan `log_transcripts: false`) — berguna untuk menelusuri
  hasil yang salah tanpa harus menonton terminal secara real-time. Kedua
  file ini berisi isi ucapan kamu, jadi ikut di-gitignore (lokal saja,
  tidak ter-commit).

### 8. Ketahanan engine (fallback & resiliensi)

- Error sementara (koneksi putus, timeout, rate limit) pada Groq akan
  di-retry otomatis sebelum dianggap gagal.
- Kalau engine utama tetap gagal, VoiceType otomatis pindah ke engine
  fallback (`whisper_small`) agar sesi tidak berhenti total — ikon tray
  jadi oranye selama fallback aktif, dan di tiap sesi baru VoiceType akan
  coba balik lagi ke engine pilihan kamu.
- Mic dikalibrasi otomatis saat startup (hanya menurunkan `vad_threshold`
  kalau mic ternyata lebih pelan dari setting — tidak pernah menaikkan,
  supaya deteksi suara tidak pernah berhenti total karena auto-kalibrasi).

### 9. Bandingkan chunk & cek versi

- Klik kanan ikon tray → **Bandingkan chunk terakhir...** — mengulang
  transkripsi chunk suara terakhir dengan engine lain (misal `groq` vs
  `openai`) dan menampilkan hasilnya berdampingan, tanpa perlu bicara
  ulang. Berguna untuk menilai kualitas engine mana yang lebih cocok.
- Klik kanan ikon tray → **Tentang...** — menampilkan versi app dan
  tanggal build (hasil `.\build.ps1`); kalau jalan dari source langsung,
  tampil "development build".

### 10. Export/import Settings

Di Settings, tombol **Export Settings...** / **Import Settings...**
menyalin seluruh `config.yaml` (termasuk API key dan daftar kata kode
suara) ke/dari file lain — berguna untuk backup atau pindah ke komputer
baru. Setelah import, restart VoiceType agar semua pengaturan terpakai.
File export berisi API key kamu — simpan dan bagikan dengan hati-hati.

---

## D. Settings (klik kanan ikon tray → Settings...)

Semua isian di Settings pakai tombol **Assign** — klik tombol, lalu lakukan
aksinya (tekan kombinasi tombol, atau klik mouse) — tidak perlu mengetik
manual:

- **Groq API key** — paste API key, atau pakai tombol "Get my API key".
- **Bahasa** — `id` (Indonesia), `en` (Inggris), atau auto-detect.
- **Hotkey (toggle)** — klik Assign, lalu tekan kombinasi tombol baru
  (misal Ctrl+Alt+V).
- **Tombol hold-to-talk** — klik Assign, lalu tekan 1 tombol keyboard yang
  mau dipakai untuk walkie-talkie style.
- **Mouse hold-to-talk** — klik Assign, lalu klik tombol mouse (atau
  kombinasi, misal klik kiri+kanan bersamaan) yang mau dipakai.

Klik **Save** untuk menyimpan — perubahan langsung aktif tanpa perlu
restart aplikasi.

---

## E. Troubleshooting

**Bicara tapi tidak ada teks yang muncul / tidak terdeteksi sama sekali:**
Kemungkinan level mic terlalu pelan dibanding `vad_threshold` di
`config.yaml`. Naikkan volume/boost mic di Windows Sound Settings, atau
turunkan nilai `vad_threshold` (coba `0.002`–`0.01`) dan `MIN_SPEECH_RMS` di
`main.py` sesuai level mic kamu.

**Muncul kata aneh seperti "Terima kasih" padahal tidak diucapkan:**
Ini halusinasi khas model Whisper saat menerima audio hampir diam/noise.
Sudah ada filter bawaan (`HALLUCINATION_PHRASES` di `main.py`), tapi kalau
masih muncul, naikkan `vad_threshold` sedikit atau tambahkan frasa yang
sering muncul ke daftar itu.

**Terasa lambat:** Pakai engine `groq` (cloud) dibanding `whisper_small`
atau `whisper_medium` (lokal) — jauh lebih cepat kalau ada internet stabil.

**App crash saat ganti engine / buka Settings:** Pastikan pakai build/kode
terbaru — bug ini (konflik thread Tkinter) sudah diperbaiki. Kalau masih
terjadi di `.exe`, build ulang (`.\build.ps1`) dari source terbaru.

**`whisper_medium` membuat aplikasi tertutup sendiri tanpa error:**
Kemungkinan besar kehabisan RAM saat memuat model (~1.5–3GB). Pakai
`whisper_small` atau `groq` saja kalau RAM komputer terbatas.

---

## F. Keluar dari aplikasi

Klik kanan ikon tray → **Keluar**.
