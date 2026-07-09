# 嵌入式设计大赛 — 机器人控制系统

三套固件 + 一套 PC 软件，分文件夹独立烧录/运行。

```
project1/
├── h753/           ← 烧录到 STM32H753ZI 开发板
├── esp8266/        ← 烧录到 ESP8266 (Arduino IDE)
├── openmv/         ← 烧录到 OpenMV Cam H7 (OpenMV IDE)
├── software/       ← PC 上位机 (Python / exe)
└── docs/           ← 通信协议文档
```

## 烧录顺序（推荐）

| 步骤 | 硬件 | 文件夹 | 工具 |
|------|------|--------|------|
| 1 | OpenMV Cam H7 | `openmv/` | OpenMV IDE |
| 2 | STM32H753ZI | `h753/` | make + ST-LINK |
| 3 | ESP8266 | `esp8266/` | Arduino IDE |
| 4 | PC | `software/` | Python 或 exe |

## 运行顺序（真实联调）

1. PC 开热点 **0920**，密码 **60663434**
2. 启动 `software/启动控制台.bat`（或 exe）
3. 给 H753、OpenMV、ESP8266 上电
4. ESP8266 自动连 WiFi 并连到 PC 的 8888/8889 端口

## 模拟验证（无硬件）

```bash
cd software
pip install -r requirements.txt
python verify_all.py          # 协议 + YOLO + TCP 联调（无 GUI）
python control_app.py --simulate
```
或双击 `software/最终验证.bat` / `software/模拟验证.bat`

## 打包 exe

```powershell
cd software
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

输出目录: `software/dist/RobotControl/`（含 `RobotControl.exe` + `models/best.pt`）

双击 `software/启动RobotControl.exe.bat` 启动；模拟模式加参数 `--simulate`。

## 硬件接线

| 模块 | H7 引脚 |
|------|---------|
| 电机 DRV8870×2 | PA0–PA7 |
| PCA9685 舵机 | PB8/PB9 I2C, PB7 OE — **LeArm 6 路 PWM → CH0~5** |
| DHT11/22 | PA8 |
| MH-Z19B CO2 | PA9/PA10 USART1 |
| OpenMV | PD8/PD9 USART3 |
| ESP8266 | PD5/PD6 USART2, PD7 EN, PD4 RST |

详细说明见各子目录 README。

## 现场联调清单

1. PC 热点 IP 确认为 **10.150.27.220**（`esp8266/esp8266_bridge.ino` 与 `software/user_settings.json`）
2. 先启动 PC 软件，再 ESP8266 上电
3. Windows 防火墙放行 **8888 / 8889**
4. H753 舵机角度、里程计时间常数需上板微调（`h753/Core/Src/motion_sequence.c`）
5. MH-Z19B 建议加电平转换（5V ↔ 3.3V）
6. LeArm 机械臂用 **7.5V/6A** 供舵机板，姿态角在 `h753/Core/Inc/arm_learm.h` 微调（见 `docs/LEARM_ARM.md`）
