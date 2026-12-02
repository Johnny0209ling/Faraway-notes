# 当前交付版本模块设计

2026-12-03：当前功能已获操作者现场完成确认；本轮范围冻结，不增加时钟、像素画、中文或双城信息。详见 [测试记录](test-report.md)。

## 数据流与模块职责

浏览器 → Flask REST → SQLite 先持久化 → paho-mqtt → Broker → umqtt.simple → 消息队列 → SSD1306。
设备完成全部分页写入后发送 displayed，Flask 幂等更新并记录一次事件，浏览器轮询状态。
服务端 Store 每次操作使用独立 SQLite 连接，支持 MQTT 后台线程；写入限流在 BEGIN IMMEDIATE 事务中执行。
设备显示调度与消息轮询每50ms进行，时间差采用 ticks_diff 兼容计数器回绕；每3秒更新一页，避免频繁全屏刷新。
队列最多16条，去重缓存64条；每30秒 sync_request，服务端每次最多补发10条，重复指令不会重入当前显示。
MQTT 发送与 displayed 业务状态独立；离线、发布失败保持 stored。上行 QoS0 的丢失通过重复下行再次确认恢复。
配置使用本项目的网络与设备标识，无需 DHT11、按钮等外设。SSL 参数需按 MicroPython 版本配置并在实际板上验证。
服务端当前采用单设备、共享邀请码；devices 表、多设备 token_hash、last_seen、多用户权限不在本轮范围。
爱心绘制优先调用驱动 `fill_rect()`，旧版驱动缺少该接口时以 `pixel()` 填充并统一刷屏；无需替换已有驱动。显示 I²C 异常停止程序且不回执，修复接线重启后继续补发；网络断线指数退避1–30秒。
已增加：WeatherService 缓存 Open-Meteo 天气，设备空闲时经 HTTP 获取并显示（weather_client.py）；时光胶囊以 scheduled_at 控制补发时机；heart 类型与文字留言共用解析、队列、去重与回执，Display 按类型绘制文字分页或爱心动画。时钟、像素画、中文、双城信息尚未实现。M6 已有使用、设计及测试文档，实测材料、PPT 与演示脚本待补充。阶段规划见 [概要设计与实施计划](../IMPLEMENTATION_PLAN.md)。
