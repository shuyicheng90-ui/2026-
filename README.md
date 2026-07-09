# PC 上位机软件

## 快速启动

```bash
# 安装依赖（首次）
pip install -r requirements.txt

# 正常模式 — 等待 ESP8266 连入
python control_app.py
# 或双击: 启动控制台.bat

# 模拟模式 — 无硬件验证 UI
python control_app.py --simulate
# 或双击: 模拟验证.bat
```

## 打包 exe

```powershell
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

输出: `dist/RobotControl/RobotControl.exe`

**打包脚本会自动：**
1. 复制 YOLO 权重到 `models/best.pt` 并打入 `dist/RobotControl/models/`
2. 运行 `verify_all.py` 做协议/YOLO/TCP 联调验证

**使用：**
1. 双击 `启动RobotControl.exe.bat` 或 `dist/RobotControl/RobotControl.exe`
2. 模拟测试: `RobotControl.exe --simulate` 或 `模拟验证.bat`

## 目录

| 路径 | 说明 |
|------|------|
| `control_app.py` | 启动入口 |
| `control/gui/` | PyQt5 界面 |
| `control/yolo/` | YOLOv11 推理 |
| `control/network/` | TCP 8888/8889 服务 |
| `simulator/` | 硬件模拟器 |
| `esp_protocol.py` | 通信协议 |
| `user_settings.json` | 用户配置模板 |

## 使用流程（真实硬件）

1. **先** 启动本软件 (`启动控制台.bat`)
2. 电脑开 WiFi 热点 `0920`
3. 给 ESP8266 烧录固件（`PC_IP` 填电脑热点 IP）
4. ESP8266 上电后会自动连入
5. 界面左下角显示温湿度/CO₂，左侧显示 OpenMV 画面

## 防火墙
Windows 防火墙需允许 Python/RobotControl.exe 的 8888、8889 端口入站。
