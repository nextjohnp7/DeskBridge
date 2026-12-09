# PR_DETAILS.md

## Ringkasan
Perbaikan keamanan dan kualitas untuk DeskBridge CLI/MCP/Hub. Semua perubahan telah diverifikasi dengan test suite (44 tes, semua lulus).

## Perbaikan Keamanan

### F-001: Isolasi eksekusi wrapper ke subprocess (core/service.py)
- **Masalah:** Wrapper CLI dieksekusi in-process via `cli_module.main(cli_args)`. Wrapper yang crash atau hang dapat menurunkan seluruh DeskBridge.
- **Perbaikan:** Eksekusi dipindahkan ke `subprocess.run(["python", "-c", code], ...)` dengan `capture_output=True`, `text=True`, `timeout=timeout` (dari `validate_timeout(None)`, batas 1-3600 detik), dan `cwd` diatur ke project root. Tidak ada `shell=True` — menggunakan list args, aman dari command injection.
- **Komit:** `fix(security): F-001 isolate wrapper execution in subprocess with timeout`
- **Status:** Sudah tercommit, belum di-push.

### F-002: Batas panjang pesan commit Git (wrappers/git/actions.py)
- **Masalah:** Fungsi `commit()` tidak membatasi panjang pesan commit. Pesan sangat besar dapat menyebabkan masalah downstream.
- **Perbaikan:** Ditambahkan `MAX_COMMIT_MESSAGE_LENGTH = 500`. Pesan kosong atau melebihi batas ditolak sebelum eksekusi.
- **Komit:** `fix(security): F-002 enforce git commit message length limit`
- **Status:** Sudah tercommit, belum di-push.

### F-003: Rate limiting endpoint install Hub (hub/app.py)
- **Masalah:** Endpoint `POST /install/<app_name>` tidak memiliki autentikasi dan rate limiting. Siapa saja yang dapat jangkau port 5000 dapat menambah wrapper baru tanpa batasan.
- **Perbaikan:** Ditambahkan rate limiting — maksimal 10 pemasangan per 60 detik per IP klien. Melampaui batas mengembalikan HTTP 429.
- **Komit:** `fix(security): F-003 add rate limiting to hub install endpoint`
- **Status:** Sudah tercommit, belum di-push.

## Perbaikan Kualitas

### F-004: Konsistensi manifest blender (wrappers/blender/manifest.json)
- **Masalah:** `args` untuk `render_scene` berupa list `["file_path", "output_path"]`, tidak konsisten dengan skema objek yang digunakan template dan wrapper lain (`{"file_path": {"type": "string", ...}}`).
- **Perbaikan:** Diubah ke format objek dengan `type` dan `description` untuk setiap argumen.
- **Komit:** Digabung dalam komit keamanan terkait.
- **Status:** Sudah tercommit, belum di-push.

## Uji Coba
- 4 tes baru ditambahkan ke `tests/test_discovery.py`:
  - `test_blender_manifest_args_is_object`
  - `test_git_commit_message_too_long_rejected`
  - `test_git_commit_empty_message_rejected`
  - `test_hub_rate_limit_blocks_excessive_calls`
- Semua 44 tes lulus (`python tests/test_discovery.py`, exit code 0).
- Compile-check semua file Python lulus (`python -m py_compile ...`).

## Catatan
- Endpoint Hub `/install/<app_name>` masih tidak memiliki autentikasi. Direkomendasikan untuk menambahkan API key atau membatasi ke localhost jika Hub diekspos ke jaringan.
- `git` dan `docker` ada di `ALLOWED_COMMANDS`. Aksi berisiko tinggi (push, rm, stop) hanya dapat diakses melalui wrapper manifest dengan konfirmasi.
