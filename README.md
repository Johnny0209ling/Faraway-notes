# Faraway Notes

独立实现，硬件仅 ESP32-S3 + SSD1306。HARDWARE_UNVERIFIED。

M0：已审阅教学仓库，配置模板和 I²C/OLED 自检已实现；实体待测。
M1、M2：代码与模拟测试完成，MQTT Broker/实体联调待验证。M3–M6：Not implemented。

## M0 配置与自检

复制 firmware/config.example.py 为 firmware/config.py，填写自己的 Wi-Fi、Broker、组和设备 ID。
OLED 接 3.3V/GND；默认 SCL GPIO4、SDA GPIO5，请按实物核对。默认 128×32，可改 128×64；尺寸不能证明分辨率。
在 MicroPython REPL 安装官方驱动：`import mip; mip.install('ssd1306'); mip.install('umqtt.simple')`。
用 VS Code/Pymakr 上传 firmware 下的 Python 文件（config.example.py 无需上传），先运行 self_test.py。
串口应打印扫描地址，并实际显示 FARAWAY NOTES。未找到配置地址即报错，不随意取第一个 I²C 设备。
安装依赖需要设备联网；也可在联网电脑用 mpremote mip install 安装。不要上传 .venv。

## 示例审阅

2026-11-23 阅读 [ESP32 示例](https://github.com/SuibeAI/ESP32S3-DHT11_v2) README/main.py/ssd1306.py，及 [Flask 示例](https://github.com/SuibeAI/IoT_Dashboard_v2) README/app.py/mqtt_client.py/requirements.txt。
前者使用 network.WLAN、umqtt.simple、GPIO4/5、128×64，DHT11 GPIO6、10秒阻塞循环；本项目移除传感器，改短轮询。
后者 Flask 模板与 paho 后台 loop_start 可借鉴，但数据更新和发布函数均留 TODO，依赖未锁版本，旧回调需迁移 paho 2。
原示例 Broker 为 broker.emqx.io，Topic sc104/0000/get_temperature 与 set_temperature；本项目不沿用原凭证/Topic。
两个根目录未见 LICENSE，因此只复用技术路线，业务代码独立编写；驱动通过官方包安装。

## M1 验证

已实现设备端短轮询、队列分页、成功 show 后回执、有限去重、重连重新订阅及同步；服务端使用 paho 2 VERSION2 回调。
运行 `.venv/Scripts/python -m pytest -q tests/test_firmware.py tests/test_mqtt.py`。
独立订阅：`python -m tools.mqtt_probe subscribe`；发送 Hello：`python -m tools.mqtt_probe publish`，两个终端均在项目根目录运行。
工具从环境读取 MQTT_HOST/PORT/GROUP_ID/DEVICE_ID/MQTT_USER/MQTT_PASSWORD/MQTT_TLS，不包含默认公共 Broker。
MQTTX 连接同一个 Broker，订阅 `sc104/<组>/faraway/<设备>/#`；down 验证发布，串口日志验证接收，up displayed 验证显示回执。
板端上行使用 QoS0，避免 umqtt 回调内 QoS1 等待导致重入；每30秒同步会重发未确认记录并重报有限缓存中的回执。
去重缓存仅64条且在重启后丢失，重启后重复显示仍可能发生，M5需增强。网络连接/部分报文读取可能短暂阻塞，MQTT socket读取超时2秒，Wi-Fi超时15秒。
M1 测试为电脑模拟，不证明实体 MQTT/OLED 已成功。


## M2 启动（Windows PowerShell）

在 faraway-notes 根目录：

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r server/requirements.txt
$env:ACCESS_TOKEN = [guid]::NewGuid().ToString('N')
$env:MQTT_HOST = '你的Broker地址'
$env:GROUP_ID = '自己的小组标识'
$env:DEVICE_ID = 'board001'
# 如 Broker 要求认证：设置 MQTT_USER、MQTT_PASSWORD；TLS 设置 MQTT_TLS=1、MQTT_PORT=8883
.venv/Scripts/python -m server.app
```

在 http://127.0.0.1:5000 打开网页，输入本次 ACCESS_TOKEN、Friend、Hello!。
数据库默认项目根目录 faraway.db，重启需用同一个路径；邀请码变更不会删除留言。
手机同局域网访问需设置 HTTP_HOST=0.0.0.0，浏览器访问电脑局域网 IP:5000，按系统实际提示配置防火墙。
跨地域需要公网可达的 Web 服务和 Broker；localhost 只能本机访问。公共 Broker 仅供无敏感课堂消息，正式部署需 HTTPS、TLS 和 Topic ACL。
目前单进程 Flask 开发服务器用于本地实验，不应直接作为公网生产服务器。
.env.example 只是配置说明，不会自动读取，必须设置环境变量。固件 config.py 与服务端组/设备/Broker 配置必须一致。

板端安装 ESP32-S3 对应 MicroPython 固件后，用 Pymakr 上传 firmware 文件并重启 main.py；依赖 ssd1306 与 umqtt.simple 按 M0 安装。
先核对 self_test，再启动 MQTTX 订阅，再通过网页发送。长留言每3秒分页，至少展示12秒；所有页面写入成功后才回执。网页最多轮询约2分钟，之后可点刷新记录。

## 文件树

```text
firmware/ config.example.py self_test.py main.py message_handler.py display_manager.py
server/ app.py config.py db.py schema.sql mqtt_service.py requirements.txt .env.example
        templates/index.html static/app.js static/style.css
tests/ test_firmware.py test_mqtt.py test_api.py
tools/ mqtt_probe.py
docs/ architecture.md api-and-mqtt.md test-report.md
```

## 验证和故障排查

运行 `.venv/Scripts/python -m pytest -q`；编译检查 `.venv/Scripts/python -m compileall -q firmware server tools`。
若状态停在 stored，依次检查 Broker 连接、双方组/设备 ID、MQTTX down、串口收到日志、OLED、MQTTX up。
仅当 up 收到 displayed 且 SQLite 状态改变才确认软件闭环；仍需观察真实屏幕才能确认实体显示。
I²C 无设备：检查供电/GND/SCL/SDA；扫描不表示已确认分辨率。显示错位：核对 OLED_HEIGHT 和模块是否确为 SSD1306。
中文/换行/控制字符在 M2 明确返回400，避免伪称默认字体支持中文。所有页面中的服务端内容经 textContent 显示，邀请码仅保存在页面内存。
断线留言保持 stored，设备每30秒请求最多10条补发；队列有界16条，未接纳的消息由后续同步重试。有限缓存去重不保证跨设备重启 exactly-once。

下一阶段 M3：NTP 时钟、REST 天气缓存、HOME/WEATHER/OFFLINE 调度。随后再按计划实现 M4、M5；现阶段这些扩展均 Not implemented。
