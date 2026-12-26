# Same installation as setup.ps1, but for a computer WITHOUT an NVIDIA GPU.
# PyTorch CPU is about 5x smaller than PyTorch CUDA (useful when the disk is small).
# Usage:  powershell -ExecutionPolicy RemoteSigned -File .\setup-cpu.ps1
#         add -SkipQwenVL to skip downloading Qwen3-VL (about 4.5 GB, used by WonderLab)
param([switch]$SkipQwenVL)

$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"

function Run-Python {
    param([string]$Python, [string[]]$Arguments)
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Installation command failed." }
}

function Without-Torch {
    param([string]$File)
    $tmp = Join-Path $env:TEMP ("cpu-" + (Split-Path $File -Leaf))
    Get-Content $File | Where-Object { $_ -notmatch '^\s*torch(vision)?==' } | Set-Content $tmp
    return $tmp
}

py -3.10 --version
if ($LASTEXITCODE -ne 0) { throw "Please install Python 3.10 (64-bit) first." }

# ========== MAIN ENVIRONMENT ==========
Write-Host "Installing Motion Quest and WonderLab (CPU)..." -ForegroundColor Cyan
if (!(Test-Path ".venv\Scripts\python.exe")) {
    py -3.10 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the main environment." }
}
$main = ".\.venv\Scripts\python.exe"
Run-Python $main @("-m", "pip", "install", "--upgrade", "pip")
Run-Python $main @("-m", "pip", "install", "--no-cache-dir", "torch==2.1.0", "torchvision==0.16.0",
                   "--index-url", "https://download.pytorch.org/whl/cpu")
Run-Python $main @("-m", "pip", "install", "--no-cache-dir", "-r", (Without-Torch "requirements-main.txt"),
                   "--find-links", "https://download.openmmlab.com/mmcv/dist/cpu/torch2.1/index.html",
                   "--only-binary=mmcv")
Run-Python $main @("-m", "pip", "check")

# ========== QWEN / COLORING / KIDOPIA ENVIRONMENT ==========
Write-Host "Installing Qwen, coloring and Kidopia dependencies (CPU)..." -ForegroundColor Cyan
if (!(Test-Path ".venv_color\Scripts\python.exe")) {
    py -3.10 -m venv .venv_color
    if ($LASTEXITCODE -ne 0) { throw "Could not create the coloring environment." }
}
$color = ".\.venv_color\Scripts\python.exe"
Run-Python $color @("-m", "pip", "install", "--upgrade", "pip")
Run-Python $color @("-m", "pip", "install", "--no-cache-dir", "torch==2.6.0", "torchvision==0.21.0",
                    "--index-url", "https://download.pytorch.org/whl/cpu")
Run-Python $color @("-m", "pip", "install", "--no-cache-dir", "-r", (Without-Torch "requirements-color.txt"))
Run-Python $color @("-m", "pip", "check")

if (-not $SkipQwenVL) {
    Write-Host "Downloading Qwen3-VL..." -ForegroundColor Cyan
    Run-Python $color @("-c", "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-VL-2B-Instruct')")
}

Write-Host "Checking main environment..."
Run-Python $main @("-c", "import torch, cv2, mediapipe, mmcv, mmengine, mmaction; print('PyTorch:', torch.__version__)")
Write-Host "Checking Qwen / Kidopia environment..."
Run-Python $color @("-c", "import torch, transformers, diffusers, peft; print('PyTorch:', torch.__version__)")

Write-Host "Installation complete (CPU)!" -ForegroundColor Green
Write-Host "Run start.ps1 to launch Wonderly."
