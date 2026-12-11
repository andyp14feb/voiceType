# VoiceType

Pengganti keyboard berbasis suara untuk Windows. Jalan di system tray (tidak
ada window yang mengganggu), tekan hotkey atau tahan tombol untuk mulai
bicara, dan apa yang kamu ucapkan langsung diketik ke aplikasi yang sedang
aktif (Notepad, Word, browser, chat, dll) — teks muncul bertahap sambil kamu
masih bicara, tidak perlu menunggu sampai selesai.

Ucapkan **"EO"** di mana saja dalam kalimat untuk menekan Enter / ganti
baris. Kata kode lain (titik, koma, dll) bisa diatur lewat Settings atau di
`config.yaml`.

---

## A. Cara Install

### Opsi 1 — Pakai `.exe` jadi (paling mudah, rekomendasi)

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

---

## B. Pilih Engine (mesin pengenal suara)

Ada 3 pilihan, bisa diganti kapan saja lewat tray menu (klik kanan ikon →
**Engine**) tanpa perlu restart aplikasi:

| Engine           | Jalan di     | Kecepatan          | Kebutuhan                        |
|------------------|--------------|--------------------|-----------------------------------|
| `whisper_small`  | Offline (PC) | Sedang             | Gratis, download model ±150MB sekali |
| `whisper_medium` | Offline (PC) | Lebih akurat, berat | Gratis, ±1.5GB, **butuh RAM besar** — hindari kalau RAM free < 4GB |
| `groq`           | Cloud        | **Paling cepat & akurat** | Gratis (ada limit harian), butuh internet + API key |

**Rekomendasi:** pakai `groq` kalau ada internet — jauh lebih cepat dan
lebih akurat untuk Bahasa Indonesia dibanding model offline di PC biasa.

Cara dapat API key Groq (gratis):
1. Klik kanan ikon tray → **Settings...**
2. Klik tombol **"Get my API key"** — akan membuka halaman
   console.groq.com/keys di browser.
3. Login/daftar gratis, buat key baru, copy.
4. Paste ke field **Groq API key** di Settings, klik **Save**.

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
| `haha enter` / `haha ganti baris` / `haha baris baru` | Enter |
| `haha titik`       | `.`                            |
| `haha koma`        | `,`                            |
| `haha tanya` / `haha tanda tanya` | `?`              |
| `haha seru` / `haha tanda seru`  | `!`               |
| `haha spasi`       | Space                          |
| `haha mundur` / `haha backspace` | Backspace        |
| `haha hapus kata`  | Ctrl+Backspace (hapus 1 kata)  |
| `haha tab`         | Tab                            |

Contoh: *"halo dunia eo"* → mengetik "halo dunia" lalu menekan Enter.

Daftar ini bisa diedit lewat `config.yaml` bagian `voice_commands`.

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
