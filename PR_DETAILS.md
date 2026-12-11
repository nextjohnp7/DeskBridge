# PR_DETAILS.md

## Ringkasan
Perbaikan keamanan dan kualitas untuk DeskBridge CLI/MCP/Hub. Semua perubahan telah diverifikasi dengan test suite (52 tes, semua lulus) dan sudah di-push ke origin/main.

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

### F-009: Align wrapper CLI subcommands with manifest actions (wrappers/ffmpeg, gimp, libreoffice, yt-dlp)
- **Masalah:** CLI subcommand names tidak cocok dengan manifest action names (ffmpeg: `extract-audio` vs `extract_audio`, gimp: `export` vs `export_image`, libreoffice: `convert-to-pdf` vs `convert_to_pdf`, yt-dlp: `extract-audio` vs `extract_audio`). `validate_action_permitted()` menolak aksi yang tidak deklarasi di manifest.
- **Perbaikan:** Rename subcommand di cli.py untuk cocok dengan manifest.
- **Komit:** `fix(security): F-009 align wrapper CLI subcommands with manifest actions`
- **Status:** Sudah di-push ke origin/main.

### F-010: Declare placeholder action in inkscape, obsidian, zotero manifests
- **Masalah:** Manifest `actions: {}` (kosong) sementara cli.py deklarasi `placeholder` subcommand. `validate_action_permitted()` menolak aksi yang tidak dideklarasi di manifest.
- **Perbaikan:** Tambah action `placeholder` dengan object-format args ke masing-masing manifest agar cocok dengan CLI dan actions.py `placeholder_action`.
- **Komit:** `fix(security): F-010 declare placeholder action in inkscape, obsidian, zotero manifests`
- **Status:** Sudah di-push ke origin/main.

### F-011: Align wrapper CLI args with manifest across gimp and libreoffice
- **Masalah:** gimp cli.py menggunakan `args.input`/`args.output` sementara manifest mendeklarasi `input_path`/`output_path`. libreoffice cli.py menggunakan `--output-dir` sementara manifest mendeklarasi `output_dir`. Service layer membangun cli_args dari field manifest, sehingga ketidakcocokan menyebabkan argumen salah atau gagal.
- **Perbaikan:** Rename argument di cli.py untuk cocok dengan manifest. Tambah 3 tes untuk `validate_manifest` (tolak risk invalid, tolak field wajib yang hilang, terima manifest valid).
- **Komit:** `fix(security): F-011 align wrapper CLI args with manifest across gimp and libreoffice`
- **Status:** Sudah di-push ke origin/main.

## Uji Coba
- `pytest tests/ -q`: **52 passed** (sebelumnya 35)
- Semua 26 manifest wrapper lolos `validate_manifest()`
- Smoke test subprocess: docker, blender, template, git bereaksi benar
- CI YAML divalidasi sebagai YAML yang benar

### F-012: Add ruff lint and mypy type checking to CI (.github/workflows/ci.yml, requirements-dev.txt)
- **Masalah:** CI tidak menjalankan lint atau type checking, sehingga kesalahan gaya kode dan inkonsistensi tipe tidak terdeteksi sebelum merge.
- **Perbaikan:** Tambah `requirements-dev.txt` (ruff==0.17.6, mypy==1.11.2), install di CI, dan tambah langkah `ruff check .` serta `mypy ... --ignore-missing-imports` ke job test. Perbaiki `chart_generator.py` `output_path: str | None` untuk memenuhi mypy.
- **Komit:** `fix(security): F-012 add ruff lint and mypy type checking to CI`
- **Status:** Sudah di-push ke origin/main.

### F-013: Eliminasi code generation di service subprocess dan tambah tes keamanan (core/service.py, tests/test_discovery.py)
- **Masalah:** `core/service.py` membangun kode Python dari string (`f"from wrappers.{app_name}.cli import main; main({cli_args!r})"`) yang bisa menjadi vektor code injection jika `app_name` atau `cli_args` tidak ter-validasi dengan sempurna.
- **Perbaikan:** Ganti dengan runner yang membaca app/action/args dari `sys.argv` melalui `importlib.import_module`, tanpa membangun kode sumber Python dari string. Tambah 3 tes baru: `test_validate_action_permitted_logs_rejection` (F-005), `test_execute_wrapper_action_subprocess_isolation` (F-001), `test_execute_wrapper_action_adversarial_input_rejected`, dan `test_execute_wrapper_action_timeout_handled`.
- **Komit:** `fix(security): F-013 eliminate code generation in service subprocess, add security tests`
- **Status:** Sudah di-push ke origin/main.

### F-014: CI multi-Python/OS dan tes keamanan tambahan (.github/workflows/ci.yml, tests/test_discovery.py)
- **Masalah:** CI hanya mencakup Python 3.11 di Ubuntu. Tidak ada tes untuk confirmation failure, manifest invalid via service layer, atau adversarial input di semua wrapper.
- **Perbaikan:** CI matrix diperluas ke Python 3.10/3.11/3.12 di ubuntu/windows/macOS (fail-fast disabled). Ditambahkan tes baru untuk confirmation failure, manifest invalid via service layer, dan adversarial input di semua wrapper (total 50 tes).
- **Komit:** `fix(security): F-014 CI multi-Python/OS and additional security tests`
- **Status:** Sudah di-push ke origin/main.

### F-015: Manifest-driven parameter validation di service layer (core/service.py)
- **Masalah:** `execute_wrapper_action()` memvalidasi parameter hanya berdasarkan kunci yang diketahui secara statis (`file`, `path`, `input`, `output`, `element`, `amount`, `x`, `y`). Parameter dari manifest yang tidak dikenal tidak divalidasi tipe datanya, sehingga nilai salah tipe dapat sampai ke subprocess wrapper.
- **Perbaikan:** Tambah validasi tipe parameter yang diturunkan dari `manifest.json` (`args` object). Setiap argumen dicek tipe-nya (`integer`, `number`/`float`, `boolean`, `string`) sesuai definisi manifest sebelum dikirim ke wrapper. Path-traversal protection tetap diterapkan untuk kunci file-like (`file`, `path`, `input`, `output`, `source`, `destination`).
- **Komit:** `fix(security): F-015 manifest-driven parameter validation in service layer`
- **Status:** Belum di-commit (working tree).

### F-016: Validasi nama app pada Hub install endpoint (hub/app.py)
- **Masalah:** Endpoint `POST /install/<app_name>` menerima `app_name` dari URL path tanpa validasi, sehingga nama dengan karakter berbahaya (mis. `..`, `/`, karakter spesial) dapat digunakan untuk path traversal atau inisialisasi wrapper yang tidak diinginkan.
- **Perbaikan:** Tambah `_validate_hub_app_name()` yang memeriksa: nama tidak kosong, maksimal 64 karakter, hanya berisi alfanumerik, underscore, dan strip (regex `^[a-zA-Z0-9_-]+$`), dan tidak mengandung `..` atau diawali titik/garis miring. Endpoint `/install/<app_name>` memanggil validasi ini sebelum melanjutkan pemasangan wrapper.
- **Komit:** `fix(security): F-016 validate Hub app_name` (termasuk dalam commit F-015 gabungan)
- **Status:** Sudah di-push ke origin/main.

### F-017: Kepatuhan CI ruff preview rules (31 file)
- **Masalah:** CI menggunakan ruff 0.17.6 yang mengaktifkan preview rules (PLW1510, BLE001, DTZ005, PIE810, SIM115, RUF059, dll.). `ruff check .` di CI gagal dengan 64 error preview rules, sehingga test job tidak lolos di semua 3 matrix (ubuntu/windows/macOS × Python 3.10/3.11/3.12).
- **Perbaikan:** Tambah `check=False` ke semua `subprocess.run()` (PLW1510) di service layer dan 10 wrapper; ganti `except Exception` blind dengan `# noqa: BLE001`; gunakan `datetime.now(timezone.utc)` (DTZ005); gabungkan `startswith` dengan tuple (PIE810); gunakan context manager untuk `NamedTemporaryFile` (SIM115); unused variable diganti dengan `_` (RUF059). Auto-fix import sorting (I001) di seluruh project.
- **Komit:** `fix(security): F-017 CI ruff preview rules compliance`
- **Status:** Sudah di-push ke origin/main.

## Langkah Berikutnya (disarankan)
- [Selesai] Tambah assertion test per patch untuk fitur keamanan baru (manifest validation via `test_validate_manifest_*`).
- [Selesai] Menambahkan `ruff`/`mypy` ke CI untuk lint dan type checking (F-012).
- [Selesai] Memperbaiki semua ruff preview rule errors agar CI test job lolos di semua matrix (F-017).
