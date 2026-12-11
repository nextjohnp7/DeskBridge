"""LibreOffice wrapper actions for DeskBridge.

Provides document-to-PDF conversion via LibreOffice headless mode.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def convert_to_pdf(input_file: str, output_dir: str) -> dict:
    """Convert an office document to PDF using LibreOffice headless.

    Args:
        input_file: Path to the input office document (.docx, .xlsx, .pptx, .odt, etc.).
        output_dir: Path to the output directory for the generated PDF.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(input_file)
        validate_path_safe(output_dir)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    if not os.path.isdir(output_dir):
        return {"ok": False, "error": f"Output directory not found: {output_dir}"}

    try:
        result = subprocess.run(
            [
                "libreoffice",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", output_dir,
                input_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            base_name = os.path.splitext(os.path.basename(input_file))[0]
            pdf_path = os.path.join(output_dir, base_name + ".pdf")
            return {"ok": True, "message": f"Converted {input_file} to {pdf_path}"}
        return {"ok": False, "error": result.stderr.strip() or f"LibreOffice exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "LibreOffice conversion timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "LibreOffice binary not found. Install LibreOffice and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"LibreOffice execution failed: {exc}"}
