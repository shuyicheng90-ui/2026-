# 协议: H7 → ESP8266 → PC

## 帧格式

```
AA BB | len(2) | type(1) | timestamp(4) | payload(N) | CRC16(2) | CC DD
```

- CRC16: Modbus, 覆盖 type + timestamp + payload
- 小端序

## 包类型

| type | 名称 | payload |
|------|------|---------|
| 0x01 | 传感器 | float temp, float hum, uint16 co2, uint8 dht_ok, uint8 co2_ok |
| 0x05 | 图像分片 | JPEG 原始字节 |
| 0xA4 | 运动命令 | uint8: 1=开始, 0=停止 |

## 示例 (传感器)

```
AA BB 0C 00 01 [ts:4] [temp:4] [hum:4] [co2:2] [dht:1] [co2:1] [crc:2] CC DD
```

## 端口

- PC TCP 8888: 数据 + 控制
- PC TCP 8889: 图像 (可选, ESP8266 双端口转发)
