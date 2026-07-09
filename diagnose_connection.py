#!/usr/bin/env python3
"""Quick ESP8266 / network connection diagnostic (no GUI)."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(_ROOT))

from control.config import PC_IP, WIFI_SSID  # noqa: E402
from control.network.diagnostics import run_network_diag  # noqa: E402
from control.yolo.detector import _resolve_weights  # noqa: E402


def main() -> None:
    print("=== RobotControl 连接诊断 ===\n")
    d = run_network_diag(expected_ssid=WIFI_SSID, expected_pc_ip=PC_IP)
    print(f"本机 IP:     {', '.join(d.pc_ips) or '(无)'}")
    print(f"电脑 WiFi:   {d.wifi_ssid or '(未连接 WLAN)'}")
    print(f"ESP 需连:    {d.expected_ssid} -> {d.expected_pc_ip}")
    w = _resolve_weights()
    print(f"YOLO 权重:   {w or '(未找到 best.pt)'}")

    if d.warnings:
        print("\n[!] 问题:")
        for x in d.warnings:
            print(f"  - {x}")
        print("\n建议:")
        for i, t in enumerate(d.tips, 1):
            print(f"  {i}. {t}")
    else:
        print("\n[OK] 网络配置与固件一致，若仍连不上请检查 ESP8266 供电与 USB/EN 接线。")

    ports = __import__("serial.tools.list_ports").tools.list_ports.comports()
    ch340 = [p.device for p in ports if "CH340" in (p.description or "") or "1A86" in (p.hwid or "")]
    print(f"\nESP8266 串口: {', '.join(ch340) if ch340 else '(未检测到 CH340，ESP 可能未插 USB)'}")


if __name__ == "__main__":
    main()
