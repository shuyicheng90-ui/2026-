# 打包为 exe
# 在 software 目录下运行: powershell -ExecutionPolicy Bypass -File build_exe.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== 安装依赖 ===" -ForegroundColor Cyan
pip install -r requirements.txt -q

Write-Host "=== 准备 YOLO 权重 ===" -ForegroundColor Cyan
$modelsDir = Join-Path $PSScriptRoot "models"
New-Item -ItemType Directory -Force -Path $modelsDir | Out-Null
$yoloSrc = "D:\桌面\农业智能装备\yolov11n_green\weights\best.pt"
if (-not (Test-Path $yoloSrc)) {
    $yoloSrc = Join-Path $PSScriptRoot "models\best.pt"
}
if (Test-Path $yoloSrc) {
    Copy-Item $yoloSrc (Join-Path $modelsDir "best.pt") -Force
    Write-Host "已复制 best.pt -> software/models/" -ForegroundColor Green
} else {
    Write-Warning "未找到 best.pt，打包后需手动放入 dist/RobotControl/models/"
}

Write-Host "=== 最终验证 ===" -ForegroundColor Cyan
python -m py_compile control_app.py esp_protocol.py simulator/mock_esp8266.py verify_all.py
python verify_all.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "验证通过" -ForegroundColor Green

Write-Host "=== PyInstaller 打包 ===" -ForegroundColor Cyan
$OutputRoot = Join-Path $PSScriptRoot "dist"
$BuildRoot = Join-Path $PSScriptRoot "build"
if (Test-Path $OutputRoot) { Remove-Item -Recurse -Force $OutputRoot }
if (Test-Path $BuildRoot) { Remove-Item -Recurse -Force $BuildRoot }

pyinstaller --noconfirm --clean RobotControl.spec
if ($LASTEXITCODE -ne 0) {
    Write-Error "PyInstaller 打包失败"
    exit $LASTEXITCODE
}

$outDir = Join-Path $OutputRoot "RobotControl"
if (-not (Test-Path (Join-Path $outDir "RobotControl.exe"))) {
    Write-Error "未找到 RobotControl.exe"
    exit 1
}

# 复制配置与 YOLO 权重到输出目录
$distModels = Join-Path $outDir "models"
New-Item -ItemType Directory -Force -Path $distModels | Out-Null
Copy-Item user_settings.json $outDir -Force
$localPt = Join-Path $PSScriptRoot "models\best.pt"
if (Test-Path $localPt) {
    Copy-Item $localPt (Join-Path $distModels "best.pt") -Force
}

Write-Host ""
Write-Host "=== 打包完成 ===" -ForegroundColor Green
Write-Host "输出目录: $outDir"
Write-Host "运行: $outDir\RobotControl.exe"
Write-Host "模拟模式: $outDir\RobotControl.exe --simulate"
if (Test-Path (Join-Path $distModels "best.pt")) {
    Write-Host "YOLO 权重已内置: models\best.pt" -ForegroundColor Green
} else {
    Write-Host "请将 best.pt 复制到 $distModels\best.pt"
}
