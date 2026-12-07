from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
for folder in (UPLOAD_DIR, OUTPUT_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# Point this to a local clone of the official TripoSR repository.
TRIPOSR_DIR = Path(os.environ.get("TRIPOSR_DIR", BASE_DIR / "TripoSR")).resolve()
PYTHON_BIN = os.environ.get("TRIPOSR_PYTHON", os.sys.executable)
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}

app = FastAPI(title="Riko Image-to-3D", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=HTMLResponse)
def home():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {
        "ok": True,
        "triposr_repo_found": (TRIPOSR_DIR / "run.py").exists(),
        "triposr_dir": str(TRIPOSR_DIR),
    }


@app.post("/api/generate")
async def generate(file: UploadFile = File(...), bake_texture: bool = True):
    suffix = ALLOWED_TYPES.get(file.content_type or "")
    if not suffix:
        raise HTTPException(400, "Chỉ nhận ảnh PNG, JPG hoặc WEBP.")
    if not (TRIPOSR_DIR / "run.py").exists():
        raise HTTPException(
            503,
            "Chưa tìm thấy TripoSR. Hãy clone repo vào thư mục TripoSR hoặc đặt biến môi trường TRIPOSR_DIR.",
        )

    job_id = uuid.uuid4().hex[:12]
    input_path = UPLOAD_DIR / f"{job_id}{suffix}"
    job_output = OUTPUT_DIR / job_id
    job_output.mkdir(parents=True, exist_ok=True)

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Ảnh vượt quá giới hạn 15 MB.")
    input_path.write_bytes(contents)

    command = [PYTHON_BIN, str(TRIPOSR_DIR / "run.py"), str(input_path), "--output-dir", str(job_output)]
    if bake_texture:
        command.append("--bake-texture")

    try:
        result = subprocess.run(
            command,
            cwd=str(TRIPOSR_DIR),
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
    except subprocess.TimeoutExpired:
        shutil.rmtree(job_output, ignore_errors=True)
        raise HTTPException(504, "Quá thời gian tạo model. Hãy thử ảnh đơn giản hơn hoặc kiểm tra GPU.")

    if result.returncode != 0:
        error_text = (result.stderr or result.stdout or "Không rõ lỗi")[-3500:]
        raise HTTPException(500, f"TripoSR gặp lỗi:\n{error_text}")

    candidates = [p for p in job_output.rglob("*") if p.suffix.lower() in {".obj", ".glb", ".ply"}]
    if not candidates:
        raise HTTPException(500, "TripoSR chạy xong nhưng không tìm thấy tệp OBJ/GLB/PLY trong thư mục kết quả.")
    model_path = max(candidates, key=lambda p: p.stat().st_size)
    return {
        "job_id": job_id,
        "filename": model_path.name,
        "format": model_path.suffix.lower().lstrip("."),
        "download_url": f"/api/download/{job_id}/{model_path.name}",
        "note": "Đây là mesh 3D thô; chưa có xương, facial rig hoặc chuẩn VRM.",
    }


@app.get("/api/download/{job_id}/{filename}")
def download(job_id: str, filename: str):
    # Prevent path traversal: only allow files directly inside this job's output tree.
    if not job_id.isalnum() or Path(filename).name != filename:
        raise HTTPException(400, "Đường dẫn không hợp lệ.")
    root = (OUTPUT_DIR / job_id).resolve()
    matches = [p for p in root.rglob(filename) if p.is_file()] if root.exists() else []
    if not matches:
        raise HTTPException(404, "Không tìm thấy model.")
    path = matches[0].resolve()
    if root not in path.parents:
        raise HTTPException(403, "Không được phép truy cập tệp này.")
    return FileResponse(path, filename=path.name)
