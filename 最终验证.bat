@echo off
cd /d "%~dp0"
echo === RobotControl 最终验证 ===
python verify_all.py
if errorlevel 1 (
    echo 验证失败
    pause
    exit /b 1
)
echo.
echo 全部通过。可运行 启动RobotControl.exe.bat 或 模拟验证.bat
pause
