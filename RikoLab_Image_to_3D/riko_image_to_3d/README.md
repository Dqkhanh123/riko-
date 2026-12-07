# RikoLab — Image to 3D (local starter)

A small local web interface for sending one image to the open-source TripoSR pipeline and downloading its mesh output. It is a starter project, not a hosted one-click service.

## What it does
- Upload PNG/JPG/WEBP (15 MB limit).
- Calls your local TripoSR `run.py` process.
- Returns the generated OBJ/GLB/PLY file for download.
- Previews GLB in the browser. OBJ/PLY can be opened in Blender.
- Keeps uploaded images and outputs on your own computer.

## Important limits
- TripoSR reconstructs a mesh from a single image; it does **not** create a production-ready articulated anime character, skeleton, facial rig, or VRM automatically.
- A model sheet with several panels is a poor single-image input. Crop one clean full-body view first.
- For a usable Riko avatar, plan additional Blender work: cleanup/retopology, UV/material correction, rigging, facial blendshapes, then VRM export.
- The TripoSR project and pretrained weights are marked MIT. Keep its copyright and permission notice when redistributing copies or substantial portions of the software. This does not erase third-party rights in the source image, nor does it guarantee that every generated output is free of all third-party claims. Read the current upstream license before commercial release.

## Requirements
- Recommended: Python 3.10 or 3.11 in a separate virtual environment.
- NVIDIA GPU with CUDA is strongly recommended. The official TripoSR README says a single image takes about 6 GB VRAM by default; actual needs vary.
- Git and a working PyTorch/CUDA installation compatible with your GPU.

## Setup (Windows PowerShell)

1. Extract this folder somewhere convenient, e.g. `C:\RikoLab`.
2. Open PowerShell in this folder and clone TripoSR:

   ```powershell
   git clone https://github.com/VAST-AI-Research/TripoSR.git
   ```

3. Create a dedicated Python 3.10 environment (do not reuse a Python 3.13 environment for this first setup):

   ```powershell
   py -3.10 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip setuptools
   ```

4. Install PyTorch following the official selector for your CUDA/GPU: https://pytorch.org/get-started/locally/ . Then install TripoSR dependencies:

   ```powershell
   cd .\TripoSR
   pip install -r requirements.txt
   cd ..
   pip install -r requirements.txt
   ```

5. Start the website:

   ```powershell
   uvicorn app:app --host 127.0.0.1 --port 8000
   ```

6. Open `http://127.0.0.1:8000` in your browser.

If TripoSR is in a different folder, set `TRIPOSR_DIR` to its absolute path before starting the server. If TripoSR uses a separate Python environment, set `TRIPOSR_PYTHON` to that environment's Python executable.

## License approach
- The RikoLab starter code in this folder is provided under MIT; see `LICENSE`.
- TripoSR remains a separate third-party component under its own MIT license; see `third_party_licenses/TripoSR-MIT.txt` and the upstream repository.
- Other dependencies retain their own licenses. This project does not grant rights to images you upload; use images you own or are authorized to use.
