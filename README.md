# VoiceType

Pengganti keyboard berbasis suara. Jalan di tray (tidak ada window yang
mengganggu), tekan hotkey untuk mulai/berhenti mendengarkan, dan apa yang kamu
ucapkan langsung diketik ke aplikasi yang sedang aktif (Notepad, Word,
browser, dll).

Ucapkan **"EO"** untuk menekan Enter / ganti baris. Kata kode lain bisa
diatur di `config.yaml` (lihat bagian `voice_commands`).

## 1. Install

```powershell
cd D:\__KALICODE\voiceType
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy config_sample.yaml config.yaml
```

`config.yaml` berisi API key kamu dan tidak di-commit ke git (sudah ada di
`.gitignore`). Edit `config.yaml`, bukan `config_sample.yaml`.

Catatan:
- Pertama kali pakai `whisper_small` atau `whisper_medium`, model akan
  otomatis di-download (±150MB untuk small, ±1.5GB untuk medium) dan
  disimpan di cache lokal — hanya sekali.
- Kalau mau pakai engine `groq` (cloud, butuh internet): daftar gratis di
  https://console.groq.com, buat API key, isi ke `config.yaml` di
  `groq_api_key`.

## 2. Pilih engine

Edit `config.yaml`, ganti baris `engine:` menjadi salah satu:

| Nilai            | Keterangan                                              |
|------------------|-----------------------------------------------------------|
| `whisper_small`  | Offline, gratis, ringan. Rekomendasi untuk PC biasa.       |
| `whisper_medium` | Offline, gratis, lebih akurat tapi lebih berat (RAM/CPU).  |
| `groq`           | Cloud, gratis (ada limit), butuh internet & API key.       |

## 3. Jalankan

```powershell
venv\Scripts\activate
python main.py
```

Akan muncul icon kecil di system tray. Ada dua cara mengontrol rekaman,
bisa dipakai bergantian:

1. **Toggle** — tekan **Ctrl+Alt+V** (default, bisa diubah di `config.yaml`
   -> `hotkey`) untuk **mulai** merekam, tekan **lagi** untuk berhenti &
   langsung diketik.
2. **Hold / walkie-talkie** — **TAHAN** tombol **Spasi** (atau **klik kiri
   mouse**, default, bisa diubah di `config.yaml` -> `push_to_talk_key` /
   `push_to_talk_mouse_button`) selama bicara, lalu **lepas** saat selesai
   — otomatis berhenti & diketik, tidak perlu menekan apa pun lagi.

Icon tray berubah merah saat sedang merekam.

Klik kanan icon tray untuk keluar dari aplikasi.

## 4. Cara pakai

1. Klik di field/aplikasi tempat kamu mau mengetik (Notepad, Word, chat, dll).
2. Tekan hotkey untuk **mulai** merekam.
3. Bicara selengkap yang kamu mau, termasuk jeda untuk berpikir — tidak ada
   batas waktu dan tidak akan terpotong otomatis.
4. Tekan hotkey **lagi** saat selesai bicara. Barulah saat itu audio
   diproses dan diketikkan ke aplikasi aktif (butuh beberapa saat tergantung
   panjang kalimat & engine yang dipakai).
5. Ucapkan **"EO"** dimana saja dalam kalimat untuk memicu Enter.
   Contoh: *"halo dunia EO"* -> mengetik "halo dunia" lalu menekan Enter.
5. Kata kode lain yang sudah disediakan (bisa diedit di `config.yaml`):
   - `titik` -> `.`
   - `koma` -> `,`
   - `tanya` -> `?`
   - `seru` -> `!`
   - `spasi` -> Space
   - `mundur` -> Backspace
   - `hapus kata` -> Ctrl+Backspace (hapus satu kata)
   - `tab` -> Tab

## 5. Jalan otomatis saat Windows start (opsional)

Buat shortcut ke `venv\Scripts\pythonw.exe main.py` (gunakan `pythonw.exe`
agar tidak ada jendela console yang muncul), lalu letakkan shortcut itu di:

```
shell:startup
```
(ketik di Run / File Explorer address bar)

## 6. Versi .exe (tidak perlu Python/venv untuk menjalankan)

Supaya tidak perlu buka terminal setiap kali, VoiceType bisa dikompilasi
jadi `VoiceType.exe` standalone pakai PyInstaller.

Build (sekali saja, atau setiap ada perubahan kode):

```powershell
venv\Scripts\activate
.\build.ps1
```

Hasilnya ada di `dist\VoiceType\VoiceType.exe`, lengkap dengan
`config.yaml` di sebelahnya (otomatis disalin dari `config.yaml` yang
sudah ada, atau dari `config_sample.yaml` kalau belum ada). Folder
`dist\VoiceType\` ini bisa dipindah/di-zip ke mana saja — isinya sudah
lengkap (±400MB karena membundel Whisper offline, ctranslate2, dll).

Setelah itu, cukup double-click `VoiceType.exe` — langsung muncul di
system tray tanpa jendela console. Buat shortcut ke file ini di Desktop
atau di `shell:startup` (lihat bagian 5) kalau mau jalan otomatis saat
Windows start.

## Catatan performa

- `whisper_small` di CPU biasa: transkripsi per kalimat pendek biasanya
  1-3 detik.
- Jika komputer terasa berat, turunkan ke `whisper_small` (bukan `medium`),
  atau pakai `groq` (transkripsi di server, hampir instan, tapi perlu
  internet).
- Bahasa campur Indonesia-Inggris didukung oleh ketiga engine; untuk hasil
  terbaik, biarkan `language: null` (auto-detect) di config.
