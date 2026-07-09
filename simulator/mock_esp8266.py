"""
模拟 ESP8266 客户端 — 连接本机 8888/8889，发送假传感器数据和测试图像。
用于无硬件时验证上位机 UI 与协议解析。

用法: python -m software.simulator.mock_esp8266
或在启动控制台时加 --simulate
"""

from __future__ import annotations

import io
import math
import socket
import struct
import sys
import threading
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from esp_protocol import (  # noqa: E402
    LegacyPacketType,
    build_legacy_frame,
)

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None


def _make_test_jpeg() -> bytes:
    """生成带色块的测试 JPEG。"""
    if Image is None:
        return bytes([
            0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01,
        ] + [0x00] * 20 + [0xFF, 0xD9])
    img = Image.new("RGB", (320, 240), (30, 30, 50))
    draw = ImageDraw.Draw(img)
    t = time.time()
    x = int(160 + 80 * math.sin(t))
    y = int(120 + 60 * math.cos(t * 0.7))
    draw.ellipse((x - 30, y - 30, x + 30, y + 30), fill=(46, 204, 113))
    draw.text((10, 10), "SIM OpenMV", fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70)
    return buf.getvalue()


def _sensor_frame(tick: int) -> bytes:
    temp = 24.0 + 2.0 * math.sin(tick * 0.1)
    hum = 55.0 + 5.0 * math.cos(tick * 0.08)
    co2 = 420 + int(30 * math.sin(tick * 0.05))
    payload = struct.pack("<ffHBB", temp, hum, co2, 1, 1)
    return build_legacy_frame(LegacyPacketType.SENSOR_DATA, payload, tick * 500)


def _image_frame(jpeg: bytes, tick: int) -> bytes:
    return build_legacy_frame(LegacyPacketType.IMAGE_CHUNK, jpeg, tick * 500)


class MockEsp8266Client(threading.Thread):
    """模拟 ESP8266 作为 TCP 客户端连到 PC 服务端。"""

    def __init__(self, host: str = "127.0.0.1", data_port: int = 8888, video_port: int = 8889):
        super().__init__(daemon=True, name="MockESP8266")
        self.host = host
        self.data_port = data_port
        self.video_port = video_port
        self._stop = threading.Event()
        self._data_sock: socket.socket | None = None
        self._video_sock: socket.socket | None = None

    def stop(self) -> None:
        self._stop.set()
        for s in (self._data_sock, self._video_sock):
            if s:
                try:
                    s.close()
                except OSError:
                    pass

    def _connect_with_retry(self, port: int, label: str) -> socket.socket | None:
        for attempt in range(30):
            if self._stop.is_set():
                return None
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((self.host, port))
                print(f"[模拟器] {label} 已连接 {self.host}:{port}")
                return s
            except OSError:
                time.sleep(0.5)
        print(f"[模拟器] {label} 连接失败")
        return None

    def run(self) -> None:
        time.sleep(1.0)  # 等待 GUI 启动 TCP 监听
        self._data_sock = self._connect_with_retry(self.data_port, "数据通道")
        self._video_sock = self._connect_with_retry(self.video_port, "视频通道")
        tick = 0
        while not self._stop.is_set():
            try:
                if self._data_sock:
                    self._data_sock.sendall(_sensor_frame(tick))
                if self._video_sock and tick % 4 == 0:
                    jpeg = _make_test_jpeg()
                    self._video_sock.sendall(_image_frame(jpeg, tick))
                tick += 1
                time.sleep(0.5)
            except OSError as e:
                print(f"[模拟器] 发送中断: {e}")
                break
        print("[模拟器] 已停止")


def main() -> None:
    print("启动 ESP8266 模拟客户端 (Ctrl+C 退出)")
    client = MockEsp8266Client()
    client.start()
    try:
        while client.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        client.stop()


if __name__ == "__main__":
    main()
