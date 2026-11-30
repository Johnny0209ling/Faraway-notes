# 测试记录

以下记录软件测试及验证范围；真实 Broker 和实体设备结果另行补充。

## 2026-11-23 软件测试

M0：完成教学示例结构分析、项目初始化与配置隔离；compileall通过。
M1：pytest tests/test_firmware.py tests/test_mqtt.py：10 passed。
M2：pytest -q：22 passed（最终复测）；compileall firmware server tools 通过。

覆盖：128×32/64分页和边界、显示写入失败不回执、非法JSON/类型/Unicode/超长消息、有限ID去重、paho订阅回调、无连接发布返回失败、Flask认证/限流/分页、先保存后发布、模拟OLED端到端回执、重复回执幂等、SQLite重启持久化、离线同步补发、错误设备回执忽略。
模拟传输使用测试 Bus，显示使用测试 OLED，验证范围为软件逻辑。

测试依赖：Flask 3.1.2、paho-mqtt 2.1.0、pytest 8.3.5。

## 未验证项目
本机未找到 mosquitto 可执行文件；本轮未连接真实 Broker、未上传实体板、未测试真实串口与 SSD1306。
硬件待实测：供电、引脚、分辨率、地址、固件、Wi-Fi、驱动、TLS均待实物核实。

## 人工验收步骤

1. self_test 记录串口扫描和屏幕照片。
2. MQTTX 订阅本组本设备 /#，运行独立 probe publish，记录 down 和设备串口。
3. 网页发送 Hello!，观察物理屏幕，再观察 up displayed 和网页状态。
4. 关闭设备发送消息，重启设备，检查补发；停止服务后重启，检查历史仍在。
5. 分别配置32/64实际面板或在相应实物上验证，记录长句分页无越界。

下一阶段 M3：实现NTP与REST天气后增加超时/缓存降级测试，并继续保留硬件待验状态直至实测。

## 补充验证记录

启动 python -m server.app 子进程，HTTP GET / 返回200，随后停止服务；该验证不包含Broker。补充I²C缺失/非法分辨率、补发最多10条、超大请求及Unicode认证头测试；超过大小限制的非JSON请求返回413。

## 2026-11-30 复测

在项目根目录运行 `.\.venv\Scripts\python.exe -m pytest -q`，结果为 **22 passed**。本次仅调整项目文档，未修改业务代码；真实 Broker 与硬件的待验证状态保持不变。
