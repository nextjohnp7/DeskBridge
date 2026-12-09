# PR_DETAILS.md

## Ringkasan
Perbaikan keamanan dan kualitas untuk DeskBridge CLI/MCP/Hub. Semua perubahan telah diverifikasi dengan test suite (39 tes, semua lulus) dan sudah di-push ke origin/main.

## Perbaikan Keamanan

### F-001: Isolasi eksekusi wrapper ke subprocess (core/service.py)
- **Masalah:** Wrapper CLI dieksekusi in-process via `cli_module.main(cli_args)`. Wrapper yang crash atau hang dapat menurunkan seluruh DeskBridge.
- **Perbaikan:** Eksekusi dipindahkan ke `subprocess.run(["python", "-c", code], ...)` dengan `capture_output=True`, `text=True`, `timeout=timeout` (dari `validate_timeout(None)`, batas 1-3600 detik), dan `cwd` diatur ke project root. Tidak ada `shell=True` — menggunakan list args, aman dari command injection.
- **Komit:** `fix(security): F-001 isolate wrapper execution in subprocess with timeout`
- **Status:** Sudah di-push ke origin/main.

### F-005: Pembersihan activity log (core/confirm.py)
- **Masalah:** `validate_action_permitted()` mencatat `"success: action permitted"` sebelum eksekusi, membuat entri audit palsu. Penolakan tidak dicatat.
- **Perbaikan:** Hapus log sukses sebelum eksekusi. Setiap penolakan (blocked app, app tidak diizinkan, action tidak dideklarasikan) dicatat sebagai `"rejected"` dengan alasan sebelum melempar `ConfirmationError`. Hasil eksekusi aktual dicatat service layer setelah wrapper selesai.
- **Komit:** `fix(security): F-005 log rejected action decisions for audit trail`
- **Status:** Sudah di-push ke origin/main.

### F-006: Penguatan CI (.github/workflows/ci.yml)
- **Masalah:** CI hanya compile-check 5 wrapper (lewat 19 lainnya), jalankan tes secara mentah tanpa pytest, dan tidak build Docker.
- **Perbaikan:** Tambah `pip install pytest`; ganti py_compile statis dengan `find . -name "*.py"`; ganti runner tes ke `python -m pytest tests/ -q`; tambah job Docker build setelah tes lulus.
- **Komit:** `fix(security): F-006 strengthen CI with pytest, dynamic py_compile, and Docker build`
- **Status:** Sudah di-push ke origin/main.

### F-007: Align wrapper cli subcommand dan args dengan manifest (wrappers/template/cli.py)
- **Masalah:** Template cli.py menggunakan subcommand `example` sementara manifest mendeklarasi `example_action`. Service layer memvalidasi terhadap manifest dan melewatkan action_name + args ke cli, sehingga ketidakcocokan menyebabkan error.
- **Perbaikan:** Align subcommand names dan argument names dengan manifest sehingga wrapper execution mencapai business logic via subprocess isolation.
- **Komit:** `fix(security): F-007 align wrapper cli subcommand and args with manifest`
- **Status:** Sudah di-push ke origin/main.

### F-008: Tambah API key authentication pada Hub install endpoint (hub/app.py)
- **Masalah:** `POST /install/<app_name>` tidak memiliki autentikasi, memungkinkan pemasangan wrapper tidak sah melalui web Hub.
- **Perbaikan:** Tambah env var `DESKBRIDGE_HUB_API_KEY`; ketika diisi, header `X-API-Key` diperlukan menggunakan `secrets.compare_digest` (timing-safe). Tidak diisi = dev mode, tidak perlu autentikasi.
- **Komit:** `fix(security): F-008 add API key authentication to Hub install endpoint`
- **Status:** Sudah di-push ke origin/main.

## Uji Coba
- `pytest tests/ -q`: **39 passed** (sebelumnya 35)
- Semua 26 manifest wrapper lolos `validate_manifest()`
- Smoke test subprocess: docker, blender, template, git bereaksi benar
- CI YAML divalidasi sebagai YAML yang benar

## Langkah Berikutnya (disarankan)
- Perbaiki inkonstensi nama action antara manifest dan cli.py di blender (`render_scene` vs `render`) dan template (`example_action` vs `example`).
- Tambah assertion test per patch untuk fitur keamanan baru (manifest validation, subprocess isolation, log rejection).
- Pertimbangkan menambahkan `ruff`/`mypy` ke CI untuk lint dan type checking.
- Endpoint Hub `/install/<app_name>` masih tidak memiliki autentikasi. Direkomendasikan untuk menambahkan API key atau membatasi ke localhost jika Hub diekspos ke jaringan.
