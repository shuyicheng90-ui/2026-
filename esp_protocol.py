"""
ESP8266 ↔ PC binary protocol (ports 8888 data, 8889 video).

Designed for the ESP8266 WiFi bridge: STM32H753 UART frames are forwarded
to the PC on TCP port 8888; OpenMV JPEG frames stream on TCP port 8889.
"""

from __future__ import annotations

import struct
from enum import IntEnum
from typing import Callable, Optional, Tuple

# ---- New bridge frame (AA 55) ----
BRIDGE_MAGIC = bytes((0xAA, 0x55))

# ---- Legacy STM32 frame (AA BB) ----
LEGACY_MAGIC = bytes((0xAA, 0xBB))
LEGACY_FOOTER = bytes((0xCC, 0xDD))


class PacketType(IntEnum):
    SENSOR_DATA = 0x01
    HEARTBEAT = 0x02
    CMD_ACK = 0x03
    IMAGE_META = 0x10


class CommandType(IntEnum):
    START_MOTION = 0xA1
    STOP_MOTION = 0xA2
    SELECT_ROUTE = 0xA3


class LegacyPacketType(IntEnum):
    SENSOR_DATA = 0x01
    MOTOR_STATUS = 0x02
    SERVO_STATUS = 0x03
    OPENMV_DATA = 0x04
    FULL_TELEMETRY = 0x10
    HEARTBEAT = 0x20
    CMD_MOTOR = 0xA1
    CMD_SERVO = 0xA2
    CMD_CONFIG = 0xA3
    CMD_MOTION = 0xA4
    IMAGE_CHUNK = 0x05


# Modbus CRC16 (same as STM32 data_protocol.c)
_CRC16_TABLE = [
    0x0000, 0xC0C1, 0xC181, 0x0140, 0xC301, 0x03C0, 0x0280, 0xC241,
    0xC601, 0x06C0, 0x0780, 0xC741, 0x0500, 0xC5C1, 0xC481, 0x0440,
    0xCC01, 0x0CC0, 0x0D80, 0xCD41, 0x0F00, 0xCFC1, 0xCE81, 0x0E40,
    0x0A00, 0xCAC1, 0xCB81, 0x0B40, 0xC901, 0x09C0, 0x0880, 0xC841,
    0xD801, 0x18C0, 0x1980, 0xD941, 0x1B00, 0xDBC1, 0xDA81, 0x1A40,
    0x1E00, 0xDEC1, 0xDF81, 0x1F40, 0xDD01, 0x1DC0, 0x1C80, 0xDC41,
    0x1400, 0xD4C1, 0xD581, 0x1540, 0xD701, 0x17C0, 0x1680, 0xD641,
    0xD201, 0x12C0, 0x1380, 0xD341, 0x1100, 0xD1C1, 0xD081, 0x1040,
    0xF001, 0x30C0, 0x3180, 0xF141, 0x3300, 0xF3C1, 0xF281, 0x3240,
    0x3600, 0xF6C1, 0xF781, 0x3740, 0xF501, 0x35C0, 0x3480, 0xF441,
    0x3C00, 0xFCC1, 0xFD81, 0x3D40, 0xFF01, 0x3FC0, 0x3E80, 0xFE41,
    0xFA01, 0x3AC0, 0x3B80, 0xFB41, 0x3900, 0xF9C1, 0xF881, 0x3840,
    0x2800, 0xE8C1, 0xE981, 0x2940, 0xEB01, 0x2BC0, 0x2A80, 0xEA41,
    0xEE01, 0x2EC0, 0x2F80, 0xEF41, 0x2D00, 0xEDC1, 0xEC81, 0x2C40,
    0xE401, 0x24C0, 0x2580, 0xE541, 0x2700, 0xE7C1, 0xE681, 0x2640,
    0x2200, 0xE2C1, 0xE381, 0x2340, 0xE101, 0x21C0, 0x2080, 0xE041,
    0xA001, 0x60C0, 0x6180, 0xA141, 0x6300, 0xA3C1, 0xA281, 0x6240,
    0x6600, 0xA6C1, 0xA781, 0x6740, 0xA501, 0x65C0, 0x6480, 0xA441,
    0x6C00, 0xACC1, 0xAD81, 0x6D40, 0xAF01, 0x6FC0, 0x6E80, 0xAE41,
    0xAA01, 0x6AC0, 0x6B80, 0xAB41, 0x6900, 0xA9C1, 0xA881, 0x6840,
    0x7800, 0xB8C1, 0xB981, 0x7940, 0xBB01, 0x7BC0, 0x7A80, 0xBA41,
    0xBE01, 0x7EC0, 0x7F80, 0xBF41, 0x7D00, 0xBDC1, 0xBC81, 0x7C40,
    0xB401, 0x74C0, 0x7580, 0xB541, 0x7700, 0xB7C1, 0xB681, 0x7640,
    0x7200, 0xB2C1, 0xB381, 0x7340, 0xB101, 0x71C0, 0x7080, 0xB041,
    0x5000, 0x90C1, 0x9181, 0x5140, 0x9301, 0x53C0, 0x5280, 0x9241,
    0x9601, 0x56C0, 0x5780, 0x9741, 0x5500, 0x95C1, 0x9481, 0x5440,
    0x9C01, 0x5CC0, 0x5D80, 0x9D41, 0x5F00, 0x9FC1, 0x9E81, 0x5E40,
    0x5A00, 0x9AC1, 0x9B81, 0x5B40, 0x9901, 0x59C0, 0x5880, 0x9841,
    0x8801, 0x48C0, 0x4980, 0x8941, 0x4B00, 0x8BC1, 0x8A81, 0x4A40,
    0x4E00, 0x8EC1, 0x8F81, 0x4F40, 0x8D01, 0x4DC0, 0x4C80, 0x8C41,
    0x4400, 0x84C1, 0x8581, 0x4540, 0x8701, 0x47C0, 0x4680, 0x8641,
    0x8201, 0x42C0, 0x4380, 0x8341, 0x4100, 0x81C1, 0x8081, 0x4040,
]


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc = (crc >> 8) ^ _CRC16_TABLE[(crc ^ byte) & 0xFF]
    return crc & 0xFFFF


def build_bridge_frame(pkt_type: int, payload: bytes = b"") -> bytes:
    header = struct.pack("<BH", pkt_type, len(payload))
    body = header + payload
    crc = crc16_modbus(body)
    return BRIDGE_MAGIC + body + struct.pack("<H", crc)


def build_command(cmd: int, payload: bytes = b"") -> bytes:
    return build_bridge_frame(cmd, payload)


def build_legacy_frame(pkt_type: int, payload: bytes = b"", timestamp: int = 0) -> bytes:
    """Build AA BB legacy frame matching STM32 data_protocol.c."""
    hdr = LEGACY_MAGIC + struct.pack("<H", len(payload)) + bytes([pkt_type]) + struct.pack("<I", timestamp)
    crc_data = hdr[4:] + payload
    crc = crc16_modbus(crc_data)
    return hdr + payload + struct.pack("<H", crc) + LEGACY_FOOTER


def build_start_motion() -> bytes:
    return build_legacy_frame(LegacyPacketType.CMD_MOTION, b"\x01")


def build_stop_motion() -> bytes:
    return build_legacy_frame(LegacyPacketType.CMD_MOTION, b"\x00")


def build_chassis_velocity(vx: int, vy: int, wz: int) -> bytes:
    """PKT_CMD_MOTOR 0xA1: int16 little-endian vx, vy, wz (-1000..1000)."""
    payload = struct.pack("<hhh", int(vx), int(vy), int(wz))
    return build_legacy_frame(LegacyPacketType.CMD_MOTOR, payload)


def build_select_route(route_id: int) -> bytes:
    """PKT_CMD_CONFIG 0xA3: route_id 0=A, 1=B — legacy frame for H753."""
    return build_legacy_frame(LegacyPacketType.CMD_CONFIG, bytes((route_id & 0xFF,)))


def parse_sensor_payload(payload: bytes) -> Optional[dict]:
    """Bridge SENSOR_DATA: float temp, float hum, uint16 co2, uint8 flags."""
    if len(payload) >= 11:
        temp, hum, co2, flags = struct.unpack("<ffHB", payload[:11])
        return {
            "temperature": temp,
            "humidity": hum,
            "co2_ppm": co2,
            "dht_valid": bool(flags & 0x01),
            "co2_valid": bool(flags & 0x02),
        }
    if len(payload) >= 10:
        temp, hum, co2, dht_valid, co2_valid = struct.unpack("<ffHBB", payload[:10])
        return {
            "temperature": temp,
            "humidity": hum,
            "co2_ppm": co2,
            "dht_valid": bool(dht_valid),
            "co2_valid": bool(co2_valid),
        }
    return None


def parse_legacy_sensor(payload: bytes) -> Optional[dict]:
    if len(payload) < 12:
        return None
    temp, hum, co2, dht_valid, co2_valid = struct.unpack("<ffHBB", payload[:12])
    return {
        "temperature": temp,
        "humidity": hum,
        "co2_ppm": co2,
        "dht_valid": bool(dht_valid),
        "co2_valid": bool(co2_valid),
    }


class BridgeFrameParser:
    """Incremental parser for AA 55 bridge frames."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, data: bytes) -> list[tuple[int, bytes]]:
        self._buf.extend(data)
        frames: list[tuple[int, bytes]] = []
        while True:
            idx = self._buf.find(BRIDGE_MAGIC)
            if idx < 0:
                if len(self._buf) > 1:
                    self._buf = self._buf[-1:]
                break
            if idx > 0:
                del self._buf[:idx]
            if len(self._buf) < 5:
                break
            pkt_type = self._buf[2]
            length = self._buf[3] | (self._buf[4] << 8)
            total = 2 + 3 + length + 2
            if len(self._buf) < total:
                break
            body = bytes(self._buf[2 : 2 + 3 + length])
            crc_recv = self._buf[2 + 3 + length] | (self._buf[2 + 3 + length + 1] << 8)
            crc_calc = crc16_modbus(body)
            if crc_recv == crc_calc:
                payload = bytes(self._buf[5 : 5 + length])
                frames.append((pkt_type, payload))
            del self._buf[:total]
        return frames


class LegacyFrameParser:
    """Incremental parser for AA BB legacy STM32 frames."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, data: bytes) -> list[tuple[int, bytes]]:
        self._buf.extend(data)
        frames: list[tuple[int, bytes]] = []
        while True:
            idx = self._buf.find(LEGACY_MAGIC)
            if idx < 0:
                if len(self._buf) > 1:
                    self._buf = self._buf[-1:]
                break
            if idx > 0:
                del self._buf[:idx]
            if len(self._buf) < 9:
                break
            length = self._buf[2] | (self._buf[3] << 8)
            pkt_type = self._buf[4]
            total = 9 + length + 4  # header(9) + payload + crc(2) + footer(2)
            if len(self._buf) < total:
                break
            if self._buf[total - 2 : total] != LEGACY_FOOTER:
                del self._buf[0:1]
                continue
            crc_data = bytes(self._buf[4 : 9 + length])
            crc_recv = self._buf[9 + length] | (self._buf[9 + length + 1] << 8)
            if crc16_modbus(crc_data) != crc_recv:
                del self._buf[0:1]
                continue
            payload = bytes(self._buf[9 : 9 + length])
            frames.append((pkt_type, payload))
            del self._buf[:total]
        return frames


class DataStreamParser:
    """Parse both bridge and legacy sensor frames from port 8888."""

    def __init__(self) -> None:
        self._bridge = BridgeFrameParser()
        self._legacy = LegacyFrameParser()

    def feed(self, data: bytes) -> list[dict]:
        events: list[dict] = []
        for pkt_type, payload in self._bridge.feed(data):
            if pkt_type == PacketType.SENSOR_DATA:
                sensor = parse_sensor_payload(payload)
                if sensor:
                    events.append({"kind": "sensor", **sensor})
            elif pkt_type == PacketType.HEARTBEAT:
                events.append({"kind": "heartbeat"})
        for pkt_type, payload in self._legacy.feed(data):
            if pkt_type == LegacyPacketType.SENSOR_DATA:
                sensor = parse_legacy_sensor(payload)
                if sensor:
                    events.append({"kind": "sensor", **sensor})
            elif pkt_type == LegacyPacketType.FULL_TELEMETRY and len(payload) >= 10:
                sensor = parse_legacy_sensor(payload[:10])
                if sensor:
                    events.append({"kind": "sensor", **sensor})
        return events


class JpegStreamParser:
    """Port 8889: legacy IMAGE_CHUNK (0x05) JPEG payloads from H7 bridge."""

    def __init__(self) -> None:
        self._legacy = LegacyFrameParser()

    def feed(self, data: bytes) -> list[bytes]:
        frames: list[bytes] = []
        for pkt_type, payload in self._legacy.feed(data):
            if pkt_type == LegacyPacketType.IMAGE_CHUNK and payload:
                jpeg = _extract_jpeg(payload)
                if jpeg:
                    frames.append(jpeg)
        return frames


def _extract_jpeg(data: bytes) -> Optional[bytes]:
    if len(data) >= 2 and data[:2] == b"\xff\xd8":
        eoi = data.find(b"\xff\xd9")
        return data if eoi < 0 else data[: eoi + 2]
    soi = data.find(b"\xff\xd8")
    if soi >= 0:
        eoi = data.find(b"\xff\xd9", soi)
        if eoi >= 0:
            return data[soi : eoi + 2]
    return None
