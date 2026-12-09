# Dokumentasi Pengguna DeskBridge

DeskBridge adalah antarmuka universal untuk mengontrol aplikasi desktop melalui agen AI. Dokumentasi ini ditujukan untuk pengguna akhir yang ingin menjalankan DeskBridge di komputer mereka.

Bahasa: Bahasa Indonesia

---

## 1. Apa itu DeskBridge?

DeskBridge memungkinkan Anda mengontrol aplikasi desktop (Blender, GIMP, Inkscape, dan lain-lain) melalui baris perintah, protokol MCP (Model Context Protocol), atau antarmuka web (CLI-Hub). Semua tindakan dicek keamanan sebelum dieksekusi, dan tidak ada data yang dikirim ke server eksternal.

### Fitur utama

| Fitur | Deskripsi |
|-------|-----------|
| Kontrol wrapper aplikasi | Jalankan aksi pada aplikasi desktop terpasang (render, export, dll.) |
| Kontrol desktop | Tangkap layar, klik, ketik, tekan tombol, gulir, seret |
| Log aktivitas | Catat semua tindakan dan keputusan konfirmasi |
| Grafik aktivitas | Buat SVG diagram statistik sukses/gagal per aplikasi |
| Server MCP | 15 alat untuk Claude Desktop, Cursor, dan agen MCP lainnya |
| Antarmuka web | Flask-based CLI-Hub untuk mengelola wrapper melalui browser |

---

## 2. Instalasi

### Syarat sistem

| Komponen | Versi minimum | Keterangan |
|----------|---------------|------------|
| Python | 3.11 | Diperlukan untuk tipe data dan sintaks `str \| None` |
| Flask | 3.0.0 | Hanya untuk CLI-Hub (antarmuka web) |
| waitress | 3.0.0 | Hanya untuk produksi CLI-Hub |
| mcp | 1.0.0 | Hanya untuk server MCP |
| pyautogui | Terbaru | Opsional — untuk kontrol desktop tanpa Hermes Agent |

Aplikasi desktop (Blender, GIMP, Inkscape, dll.) **tidak disertakan** dan harus diinstal terpisah. Tambahkan ke sistem PATH agar DeskBridge dapat memanggilnya.

### Langkah 1: Clone repositori

```bash
git clone https://github.com/nextjohnp7/DeskBridge.git
cd DeskBridge
```

### Langkah 2: Instal dependensi Python

```bash
pip install -r requirements.txt
```

Dependensi inti wrapper menggunakan hanya Python standard library. Flask, waitress, dan mcp hanya diperlukan untuk transport tambahan.

### Langkah 3: Verifikasi instalasi

```bash
python deskbridge.py wrappers
```

Keluaran yang diharapkan:

```text
  - blender v0.1.0 (blender)
  - gimp v0.1.0 (gimp)
  - inkscape v0.1.0 (inkscape)
  - obsidian v0.1.0 (obsidian)
  - zotero v0.1.0 (zotero)
```

---

## 3. Panduan Mulai Cepat

### Langkah 1: Lihat daftar aplikasi yang berjalan (rendah risiko, tidak perlu konfirmasi)

```bash
python deskbridge.py desktop list-apps
```

Jika tidak ada backend desktop yang tersedia, Anda akan melihat:

```text
No desktop backend is available
Install Hermes Agent (for the computer_use backend) or install pyautogui
(for the PyAutoGUI backend), or register a custom DesktopBackend subclass.
```

### Langkah 2: Coba aksi wrapper (Blender render — risiko menengah)

Blender membutuhkan `--file` dan `--output`:

```bash
python deskbridge.py blender render --file scene.blend --output out.png --confirm
```

Tanpa Blender terinstal, keluaran:

```text
Wrapper: Blender v0.1.0 (blender)
[FAILED] Blender binary not found. Install Blender and add it to PATH.
```

### Langkah 3: Coba GIMP export (risiko menengah)

```bash
python deskbridge.py gimp export --input photo.xcf --output photo.png --confirm
```

### Langkah 4: Lihat log aktivitas

```bash
python deskbridge.py log
```

### Langkah 5: Buat grafik aktivitas

```bash
python deskbridge.py chart
```

Buka `reports/activity_chart.svg` di browser untuk melihat diagram batang SVG.

---

## 4. Kontrol Desktop (CLI)

```bash
python deskbridge.py desktop <aksi> [opsi]
```

Tindakan tersedia:

| Aksi | Deskripsi | Opsi utama | Konfirmasi |
|------|-----------|------------|------------|
| `capture` | Tangkap screenshot | `--app`, `--mode som\|vision\|ax` | Tidak (rendah) |
| `click` | Klik elemen/koordinat | `--element`, `--coordinate X Y`, `--app`, `--button`, `--delivery-mode`, `--confirm` | Ya (menengah) |
| `type` | Ketik teks | `teks`, `--app`, `--delivery-mode`, `--confirm` | Ya (meninggi) |
| `key` | Tekan kombinasi tombol | `tombol` (ctr+s, return), `--app`, `--delivery-mode`, `--confirm` | Ya (tinggi) |
| `scroll` | Gulir | `arah` (up/down/left/right), `--amount`, `--app`, `--delivery-mode` | Tidak (rendah) |
| `drag` | Seret dari titik ke titik | `--from-element`, `--from-coordinate X Y`, `--to-element`, `--to-coordinate X Y`, `--confirm` | Ya (tinggi) |
| `list-apps` | Daftar aplikasi berjalan | — | Tidak (rendah) |
| `list-windows` | Daftar jendela terbuka | — | Tidak (rendah) |
| `focus-app` | Fokus aplikasi | `app`, `--raise-window` | Ya (menengah) |

**Contoh:**

```bash
# Tangkap screenshot
python deskbridge.py desktop capture --confirm

# Klik koordinat (500, 300)
python deskbridge.py desktop click --coordinate 500 300 --confirm

# Ketik teks
python deskbridge.py desktop type "Halo, DeskBridge!" --confirm

# Tekan tombol panas
python deskbridge.py desktop key ctrl+s --confirm

# Gulir ke bawah
python deskbridge.py desktop scroll down --amount 5 --confirm

# Daftar aplikasi (tidak perlu konfirmasi)
python deskbridge.py desktop list-apps
```

Tindakan berisiko (`click`, `type`, `key`, `drag`) memerlukan konfirmasi `y/n` kecuali `--confirm` diberikan.

---

## 5. Pengelolaan Wrapper

### Lihat semua wrapper

```bash
python deskbridge.py wrappers
```

### Instal wrapper baru

```bash
python deskbridge.py install <nama_app>
```

Membuat scaffold di `wrappers/<nama_app>/` dengan `manifest.json`, `actions.py`, dan `cli.py`. Sunting file tersebut untuk menentukan aksi nyata.

### Jalankan aksi wrapper

```bash
python deskbridge.py <nama_app> <nama_aksi> [argumen] --confirm
```

**Contoh:**

```bash
python deskbridge.py blender render --file scene.blend --output out.png --confirm
python deskbridge.py gimp export --input photo.xcf --output photo.png --confirm
```

---

## 6. Server MCP (Model Context Protocol)

DeskBridge menyediakan server MCP sehingga agen AI seperti Claude Desktop dan Cursor dapat terhubung tanpa kode khusus.

### Jalankan server MCP

```bash
pip install mcp
python mcp_server.py
```

Server berkomunikasi melalui stdio dan mengekspos 15 alat:

| Alat | Deskripsi |
|------|-----------|
| `desktop_capture` | Tangkap screenshot |
| `desktop_click` | Klik elemen/koordinat |
| `desktop_type` | Ketik teks |
| `desktop_key` | Tekan kombinasi tombol |
| `desktop_scroll` | Gulir |
| `desktop_drag` | Seret antar titik |
| `desktop_list_apps` | Daftar aplikasi berjalan |
| `desktop_list_windows` | Daftar jendela terbuka |
| `desktop_focus_app` | Fokus aplikasi |
| `desktop_list_backends` | Daftar backend desktop |
| `wrapper_call` | Panggil aksi wrapper |
| `wrapper_install` | Instal wrapper baru |
| `wrapper_list` | Daftar wrapper terpasang |
| `activity_log_read` | Baca log aktivitas |
| `activity_chart_generate` | Buat grafik aktivitas |

### Konfigurasi di Hermes Agent

Tambahkan ke `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  deskbridge:
    command: "python"
    args: ["path/to/DeskBridge/mcp_server.py"]
```

Ganti `path/to/DeskBridge/mcp_server.py` dengan jalur nyata ke instalasi DeskBridge Anda. Restart Hermes Agent.

### Konfigurasi di Claude Desktop

Tambahkan ke `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "deskbridge": {
      "command": "python",
      "args": ["path/to/DeskBridge/mcp_server.py"]
    }
  }
}
```

---

## 7. Antarmuka Web (CLI-Hub)

CLI-Hub adalah antarmuka registry berbasis Flask untuk mengelola wrapper melalui browser.

### Pengembangan

```bash
python hub/app.py
```

Buka `http://127.0.0.1:5000/`.

### Produksi (waitress)

```bash
python hub/run_production.py
```

---

## 8. Model Keamanan

DeskBridge dirancang agar aman, dapat diaudit, dan transparan. Setiap tindakan melewati pemeriksaan keamanan terpusat sebelum dieksekusi.

### Konfirmasi keamanan

| Tingkat risiko | Perilaku |
|----------------|----------|
| **rendah** | Disetujui otomatis, tanpa prompt |
| **menengah** | Memerlukan konfirmasi y/n eksplisit (atau `--confirm`) |
| **tinggi** | Memerlukan konfirmasi y/n eksplisit (atau `--confirm`) |

Di sesi non-interaktif (tanpa TTY, contohnya CI/CD atau server MCP), tindakan menengah/tinggi **ditolak** kecuali `--confirm` diberikan.

### Daftar putih (pembatasan perintah)

Hanya aplikasi dengan wrapper terpasang di `wrappers/<app>/manifest.json` yang dapat dieksekusi. Hanya aksi yang dideklarasi di `actions` manifest yang diizinkan. Aplikasi dan aksi yang tidak dikenal **ditolak sebelum eksekusi**.

### Validasi parameter

Semua parameter divalidasi tipe dan rentang sebelum dilewatkan ke wrapper:
- Parameter integer harus berupa integer (pengubahan string dicoba).
- Parameter numerik dapat memiliki batas `min`/`max`.
- Parameter koordinat harus pasangan `[x, y]` dalam batas yang valid.
- Parameter yang tidak valid menghasilkan kesalahan dan mencegah eksekusi.

### Aplikasi yang diblokir

Aplikasi dalam daftar blokir keamanan (`BLOCKED_APPS` di `core/confirm.py`) ditolak meskipun wrapper terpasang.

### Sanitisasi log aktivitas

Setiap tindakan dan keputusan konfirmasi dicatat ke `logs/activity.log` sebagai satu record JSON per baris (JSON Lines / NDJSON):

```json
{
  "timestamp": "2026-11-26T10:30:00.123456",
  "version": 1,
  "app": "blender",
  "action": "render",
  "args": {"file": "[REDACTED]", "output": "[REDACTED]"},
  "status": "success",
  "message": "Render completed"
}
```

Nilai sensitif (jalur file, isi teks, kata sandi, token) otomatis diganti dengan `"[REDACTED]"`.

### Rotasi log

Ketika `logs/activity.log` melebihi 10 MB, berkas diputar ke `activity.log.1`, `activity.log.2`, dst., hingga 5 rotasi. Rotasi tertinggi dihapus secara otomatis.

### Retensi

Record log lebih tua dari 30 hari otomatis dihapus pada setiap penulisan. Atur `RETENTION_DAYS = 0` di `core/activity_log.py` untuk menonaktifkan.

---

## 9. Pemecahan Masalah

| Masalah | Kemungkinan penyebab | Solusi |
|---------|---------------------|--------|
| `No desktop backend is available` | Tidak ada Hermes agent dan tidak ada PyAutoGUI | Instal `pyautogui` atau jalankan di dalam Hermes Agent |
| `Application 'X' is not installed or not allowed` | Wrapper belum terpasang | Jalankan `python deskbridge.py install X` |
| `Action 'X' is not declared for application 'Y'` | Aksi tidak ada dalam manifest | Periksa `wrappers/Y/manifest.json` untuk aksi yang tersedia |
| `X binary not found` | Aplikasi desktop belum diinstal | Instal aplikasi desktop dan tambahkan ke PATH |
| `Cannot confirm in non-interactive session` | Berjalan di CI/MCP tanpa `--confirm` | Tambahkan flag `--confirm` atau jalankan di terminal interaktif |
| `EOFError when reading input` | stdin bukan TTY | Gunakan flag `--confirm` atau jalankan secara interaktif |
| `ModuleNotFoundError: No module named 'mcp'` | Paket mcp belum terpasang | `pip install mcp` |
| `ModuleNotFoundError: No module named 'flask'` | Flask belum terpasang | `pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'waitress'` | waitress belum terpasang | `pip install -r requirements.txt` |
| `Permission denied` pada berkas log | Izin berkas | Periksa izin direktori `logs/` |
| Chart SVG kosong | Belum ada aktivitas tercatat | Jalankan beberapa tindakan, kemudian `python deskbridge.py chart` |

### Tips debug

**Periksa backend desktop yang tersedia:**

```bash
python -c "from core.desktop_control import DesktopController; c = DesktopController(); print(c.list_backends())"
```

**Periksa statistik log aktivitas:**

```bash
python -c "from core.activity_log import get_log_stats; import json; print(json.dumps(get_log_stats(), indent=2))"
```

**Validasi semua wrapper dimuat dengan benar:**

```bash
python -c "
from core.service import list_wrappers
result = list_wrappers()
for w in result['wrappers']:
    print(f\"{w['name']} v{w['version']}: {len(w.get('actions', {}))} actions\")
"
```

---

## 10. Pertanyaan Umum (FAQ)

**Q: Apakah saya memerlukan Hermes Agent untuk menjalankan DeskBridge?**

A: Tidak. CLI, eksekusi wrapper, log aktivitas, pembuatan grafik, dan CLI-Hub semua bekerja tanpa Hermes Agent. Hanya kontrol desktop yang memerlukan Hermes Agent (backend computer_use) atau PyAutoGUI.

**Q: Bisakah saya menggunakan DeskBridge dengan Claude Desktop?**

A: Ya. Konfigurasikan server MCP (lihat "Konfigurasi di Claude Desktop" di atas) dan Claude Desktop dapat memanggil semua 15 alat DeskBridge.

**Q: Apakah jalur file saya dicatat?**

A: Jalur file dan nilai sensitif lainnya otomatis diganti dengan `"[REDACTED]"`. Nama kunci dipertahankan untuk keperluan audit.

**Q: Bisakah saya menambahkan backend desktop sendiri?**

A: Ya. Subclass `DesktopBackend` dari `core.desktop_control` dan daftarkan dengan `register_backend()`. Lihat bagian "Backend desktop yang dapat dihubungkan" di README.md.

**Q: Bagaimana cara berkontribusi wrapper baru?**

A: Buat `wrappers/<app>/` dengan `manifest.json`, `actions.py`, dan `cli.py`. Tidak perlu perubahan pada `core/`. Lihat "Kontrak Wrapper" di README.md dan `CONTRIBUTING.md`.

---

## 11. Distribusi

### Platform yang didukung

| Platform | Status | Catatan |
|----------|--------|---------|
| Windows 10/11 | Didukung | Platform pengembangan utama |
| Linux (Ubuntu 22.04+) | Didukung | Diuji di CI |
| macOS 12+ | Didukung | Tidak diuji secara aktif |

### Instalasi dari sumber

```bash
git clone https://github.com/nextjohnp7/DeskBridge.git
cd DeskBridge
pip install -r requirements.txt
python deskbridge.py wrappers
```

### Dengan Docker

```bash
docker build -t deskbridge .
docker run --rm deskbridge python deskbridge.py wrappers
```

### Jalankan CLI-Hub

Pengembangan:

```bash
python hub/app.py
# Buka http://127.0.0.1:5000/
```

Produksi (waitress):

```bash
python hub/run_production.py
```

### Jalankan server MCP

```bash
pip install mcp
python mcp_server.py
```

---

Akhir dari dokumentasi pengguna.