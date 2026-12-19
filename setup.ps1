$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\backend"

function Run-Python {
    param(
        [string]$Python,
        [string[]]$Arguments
    )

    & $Python @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "Installation command failed."
    }
}

# Check Python version
py -3.10 --version

if ($LASTEXITCODE -ne 0) {
    throw "Please install Python 3.10 (64-bit) first."
}

# ==========================================
# MAIN ENVIRONMENT
# ==========================================

Write-Host "Installing Motion Quest and WonderLab..." -ForegroundColor Cyan

if (!(Test-Path ".venv\Scripts\python.exe")) {
    py -3.10 -m venv .venv

    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the main environment."
    }
}

$main = ".\.venv\Scripts\python.exe"

Run-Python $main @(
    "-m", "pip", "install", "--upgrade", "pip"
)

# PyTorch with CUDA 12.1

Run-Python $main @(
    "-m", "pip", "install",
    "torch==2.1.0+cu121",
    "torchvision==0.16.0+cu121",
    "--index-url",
    "https://download.pytorch.org/whl/cu121"
)

# All other main dependencies, including the MMCV wheel

Run-Python $main @(
    "-m", "pip", "install",
    "-r", "requirements-main.txt",
    "--find-links",
    "https://download.openmmlab.com/mmcv/dist/cu121/torch2.1/index.html",
    "--only-binary=mmcv"
)

Run-Python $main @("-m", "pip", "check")

# ==========================================
# QWEN AND COLORING ENVIRONMENT
# ==========================================

Write-Host "Installing Qwen and coloring dependencies..." -ForegroundColor Cyan

if (!(Test-Path ".venv_color\Scripts\python.exe")) {
    py -3.10 -m venv .venv_color

    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the coloring environment."
    }
}

$color = ".\.venv_color\Scripts\python.exe"

Run-Python $color @(
    "-m", "pip", "install", "--upgrade", "pip"
)

# PyTorch with CUDA 12.4

Run-Python $color @(
    "-m", "pip", "install",
    "torch==2.6.0+cu124",
    "torchvision==0.21.0+cu124",
    "--index-url",
    "https://download.pytorch.org/whl/cu124"
)

Run-Python $color @(
    "-m", "pip", "install",
    "-r", "requirements-color.txt"
)

Run-Python $color @("-m", "pip", "check")

# ==========================================
# DOWNLOAD LOCAL QWEN MODEL
# ==========================================

Write-Host "Downloading Qwen3-VL..." -ForegroundColor Cyan

Run-Python $color @(
    "-c",
    "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-VL-2B-Instruct')"
)

# ==========================================
# CHECK INSTALLATIONS
# ==========================================

Write-Host "Checking main environment..."

Run-Python $main @(
    "-c",
    "import torch, cv2, mediapipe, mmcv, mmengine, mmaction; from mmaction.apis import init_recognizer; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available())"
)

Write-Host "Checking Qwen environment..."

Run-Python $color @(
    "-c",
    "import torch; from transformers import Qwen3VLForConditionalGeneration, AutoProcessor; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available())"
)

Write-Host "Installation complete!" -ForegroundColor Green
Write-Host "Run start.ps1 to launch Wonderly."