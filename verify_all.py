#!/usr/bin/env python3
"""Headless integration checks before packaging."""

from __future__ import annotations

import struct
import sys
import threading
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from esp_protocol import (  # noqa: E402
    LegacyPacketType,
    build_legacy_frame,
    build_start_motion,
    build_stop_motion,
    parse_legacy_sensor,
)
from esp_protocol import DataStreamParser, JpegStreamParser, LegacyFrameParser  # noqa: E402


def _ok(name: str) -> None:
    print(f"  [OK] {name}")


def _fail(name: str, detail: str = "") -> None:
    msg = f"  [FAIL] {name}"
    if detail:
        msg += f": {detail}"
    print(msg)
    raise SystemExit(1)


def test_protocol() -> None:
    print("=== 协议解析 ===")
    payload = struct.pack("<ffHBB", 25.5, 60.0, 420, 1, 1)
    frame = build_legacy_frame(LegacyPacketType.SENSOR_DATA, payload, 1000)
    parser = LegacyFrameParser()
    parsed = parser.feed(frame)
    if not parsed or parsed[0][0] != LegacyPacketType.SENSOR_DATA:
        _fail("legacy sensor frame")
    sensor = parse_legacy_sensor(parsed[0][1])
    if not sensor or abs(sensor["temperature"] - 25.5) > 0.01:
        _fail("sensor payload")
    _ok("传感器帧 AA BB")

    start = build_start_motion()
    stop = build_stop_motion()
    if start[4] != LegacyPacketType.CMD_MOTION or start[9] != 0x01:
        _fail("start motion command")
    if stop[4] != LegacyPacketType.CMD_MOTION or stop[9] != 0x00:
        _fail("stop motion command")
    _ok("启停命令 0xA4")

    from esp_protocol import build_chassis_velocity, build_select_route
    vel = build_chassis_velocity(400, 0, -200)
    if vel[4] != LegacyPacketType.CMD_MOTOR or len(vel) < 15:
        _fail("chassis velocity command")
    _ok("底盘速度命令 0xA1")

    route = build_select_route(0)
    if route[4] != LegacyPacketType.CMD_CONFIG or route[9] != 0:
        _fail("select route command")
    _ok("路线命令 0xA3")

    stream = DataStreamParser()
    events = list(stream.feed(frame))
    if not events or events[0].get("kind") != "sensor":
        _fail("DataStreamParser sensor")
    _ok("DataStreamParser")

    jpeg = bytes([0xFF, 0xD8, 0xFF, 0xD9])
    img_frame = build_legacy_frame(LegacyPacketType.IMAGE_CHUNK, jpeg, 2000)
    jparser = JpegStreamParser()
    frames = list(jparser.feed(img_frame))
    if not frames or frames[0] != jpeg:
        _fail("IMAGE_CHUNK JPEG")
    _ok("视频帧 IMAGE_CHUNK")


def test_yolo() -> None:
    print("=== YOLO 推理 ===")
    from control.yolo.detector import YoloDetector

    det = YoloDetector()
    if not det.enabled:
        _fail("YOLO 模型未加载", str(det.weights_path))
    _ok(f"权重: {det.weights_path.name} ({det.weights_path.stat().st_size // 1024} KB)")

    import io

    try:
        from PIL import Image
    except ImportError:
        _fail("Pillow 未安装")
        return

    img = Image.new("RGB", (320, 240), (46, 204, 113))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    out = det.process_jpeg(buf.getvalue())
    if out is None or out.size == 0:
        _fail("YOLO 推理输出为空")
    _ok(f"推理输出 {out.shape[1]}x{out.shape[0]}")


def test_tcp_integration() -> None:
    print("=== TCP 模拟联调 ===")
    from control.network.tcp_servers import DataServer, VideoServer
    from simulator.mock_esp8266 import MockEsp8266Client

    sensors: list[dict] = []
    frames: list[bytes] = []
    status: list[str] = []

    data_srv = DataServer(18888, sensors.append, status.append)
    video_srv = VideoServer(18889, frames.append, status.append)
    data_srv.start()
    video_srv.start()
    time.sleep(0.3)

    mock = MockEsp8266Client(host="127.0.0.1", data_port=18888, video_port=18889)
    mock.start()

    deadline = time.time() + 8.0
    while time.time() < deadline:
        if sensors and frames:
            break
        time.sleep(0.2)

    mock.stop()
    data_srv.stop()
    video_srv.stop()
    mock.join(timeout=2)

    if not sensors:
        _fail("未收到模拟传感器数据")
    if not frames:
        _fail("未收到模拟视频帧")
    s = sensors[-1]
    if not (15 < s["temperature"] < 35 and 40 < s["humidity"] < 80):
        _fail("传感器数值异常", str(s))
    _ok(f"传感器 {len(sensors)} 包, 视频 {len(frames)} 帧")


def main() -> None:
    print("RobotControl 最终验证\n")
    test_protocol()
    test_yolo()
    test_tcp_integration()
    print("\n=== 全部通过 ===")


if __name__ == "__main__":
    main()
