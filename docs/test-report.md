# 测试记录 2026-11-23

M0：两个教学仓库README和指定源码已通过GitHub连接器读取；新建独立Git仓库，配置隔离；compileall通过。
M1：pytest tests/test_firmware.py tests/test_mqtt.py：10 passed。
M2：pytest -q：22 passed（最终复测）；compileall firmware server tools 通过。

覆盖：128×32/64分页和边界、显示写入失败不回执、非法JSON/类型/Unicode/超长消息、有限ID去重、paho订阅回调、无连接发布返回失败、Flask认证/限流/分页、先保存后发布、模拟OLED端到端回执、重复回执幂等、SQLite重启持久化、离线同步补发、错误设备回执忽略。
模拟传输为测试 Bus，显示为测试 OLED；没有把模拟当作真实 MQTT Broker 或真实 OLED。

依赖安装首次因网络权限失败；授权网络后安装 Flask 3.1.2/paho-mqtt 2.1.0/pytest 8.3.5 成功。
本机未找到 mosquitto 可执行文件；本轮未连接真实 Broker、未上传实体板、未测试真实串口与 SSD1306。
HARDWARE_UNVERIFIED：供电、引脚、分辨率、地址、固件、Wi-Fi、驱动、TLS均待实物核实。

人工验收：
1. self_test 记录串口扫描和屏幕照片。
2. MQTTX 订阅本组本设备 /#，运行独立 probe publish，记录 down 和设备串口。
3. 网页发送 Hello!，观察物理屏幕，再观察 up displayed 和网页状态。
4. 关闭设备发送消息，重启设备，检查补发；停止服务后重启，检查历史仍在。
5. 分别配置32/64实际面板或在相应实物上验证，记录长句分页无越界。

下一阶段 M3：实现NTP与REST天气后增加超时/缓存降级测试，并继续保留硬件待验状态直至实测。

补充验证：真实启动 python -m server.app 子进程，HTTP GET / 返回200，随后终止子进程；此测试不包含Broker。补充I²C缺失/非法分辨率、补发最多10条、超大请求及Unicode认证头测试。超大非JSON请求最初返回400，修复入口大小检查后应返回413。
