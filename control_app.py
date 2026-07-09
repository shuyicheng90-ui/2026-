#!/usr/bin/env python3
"""机器人控制台 — 启动入口

用法:
  python control_app.py              # 正常模式，等待 ESP8266 连接
  python control_app.py --simulate   # 模拟模式，自动注入测试数据
"""
import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description="嵌入式设计大赛 — 机器人控制台")
    parser.add_argument(
        "--simulate", "-s",
        action="store_true",
        help="模拟模式：无硬件时自动发送测试传感器/图像数据",
    )
    args = parser.parse_args()

    mock = None
    if args.simulate:
        from simulator.mock_esp8266 import MockEsp8266Client
        mock = MockEsp8266Client()
        mock.start()
        print("[控制台] 模拟模式已启用")

    from control.gui.main_window import run_app
    run_app(simulate=args.simulate)

    if mock:
        mock.stop()


if __name__ == "__main__":
    main()
