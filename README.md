# Faraway Notes（远方来信）

基于 ESP32-S3 与 SSD1306 OLED 的远程留言系统，用于移动物联网课程实践。用户通过手机或电脑网页提交留言，Flask 服务端先将消息保存到 SQLite，再经 MQTT 发送至设备。设备完成分页展示后上报回执，网页据此更新消息状态。

## 1. 功能与验证状态

当前版本覆盖 M0–M2：环境配置与 OLED 自检、MQTT 双向通信、网页英文留言及显示回执；另已实现 RESTful 天气（M3）、远程爱心（M4）与时光胶囊（M5）。截至 **2026-12-03**，操作者确认当前版本功能已完成现场联调。本轮已核实 I²C、Wi-Fi、MQTT 订阅和天气更新日志，并修复旧版 SSD1306 驱动导致爱心崩溃的问题；软件回归 **84 项通过**。现场完成反馈与逐项证据范围见 [测试记录](docs/test-report.md)。

**本轮功能范围已冻结，暂不新增功能。** 保留现有留言、天气、爱心、时光胶囊和基础离线恢复；未实现的扩展不计入本轮交付。

| 功能 | 当前情况 |
|---|---|
| OLED 自检 | 提供 I²C 扫描、配置地址检查及开机显示脚本；本轮操作者确认联调完成 |
| 网页留言 | 支持邀请码、输入校验、限流、历史记录及状态查询 |
| 留言展示 | 支持可打印 ASCII、自动分页、显示队列和有限去重 |
| MQTT 通信 | 已实现下行指令、上行回执、重连订阅与补发；已连接真实 Broker；本轮操作者确认联调完成 |
| 持久化 | SQLite 保存留言及显示事件，支持服务重启后查询 |
| 天气（F06） | 服务端缓存 Open-Meteo 天气，提供 `GET /api/device/weather`；设备空闲画面显示天气，本轮操作者确认联调完成 |
| 时光胶囊（F09） | 网页选择北京时间送达时间，到期前隐藏正文，到期后经同步下发 |
| 远程爱心（F07） | 网页一键发送，设备播放 6 秒跳动爱心并回执，本轮操作者确认联调完成 |
| 范围外扩展 | 时钟、像素画、中文和双城信息未实现，本轮不安排开发 |

详细设计见 [概要设计与实施计划](IMPLEMENTATION_PLAN.md)，验证范围见 [测试记录](docs/test-report.md)。

组员联调操作见 [同一热点访问留言网页 SOP](docs/hotspot-web-sop.md)，包含服务启动、邀请码查看、局域网网址分享及访问故障排查。

## 2. 运行环境与硬件接线

- 服务端：Python、Flask、paho-mqtt、SQLite；以下命令以 Windows PowerShell 为例。
- 设备端：ESP32-S3、MicroPython、SSD1306 I²C OLED，以及 `ssd1306`、`umqtt.simple` 驱动。
- 调试工具：VS Code/Pymakr、串口终端和 MQTTX。
- 网络：电脑与设备均能访问同一个 MQTT Broker；Broker 需自行准备并配置。

| OLED 引脚 | ESP32-S3 默认连接 |
|---|---|
| VCC | 3.3V，接线前核对模块供电规格 |
| GND | GND |
| SCL | GPIO4 |
| SDA | GPIO5 |

程序固定使用 128 像素宽度，高度支持 32 或 64，默认 `OLED_HEIGHT = 32`。默认 I²C 地址为 `0x3C`。接线、地址和分辨率均需按实际模块确认；I²C 扫描结果不能确定分辨率。

## 3. 安装与启动服务端

在项目根目录打开 PowerShell，创建虚拟环境并安装依赖：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r server/requirements.txt
```

在同一终端设置配置并启动服务：

```powershell
$env:ACCESS_TOKEN = [guid]::NewGuid().ToString('N')
$env:MQTT_HOST = '你的Broker地址'
$env:MQTT_PORT = '1883'
$env:GROUP_ID = '自己的小组标识'
$env:DEVICE_ID = 'board001'
# Broker 需要认证时，另行设置 MQTT_USER 和 MQTT_PASSWORD。
# 启用 TLS 时，设置 MQTT_TLS='1'，并按 Broker 配置 MQTT_PORT。
$env:ACCESS_TOKEN
.\.venv\Scripts\python.exe -m server.app
```

记录终端输出的邀请码，在 [本机网页](http://127.0.0.1:5000) 填写邀请码、昵称 `Friend` 和留言 `Hello!`。天气功能使用同一个邀请码：将其填入板端 `config.py` 的 `ACCESS_TOKEN`，更换邀请码时两端一起更新。邀请码至少 16 个字符，以上命令会生成随机值。

| 配置项 | 用途与默认值 |
|---|---|
| `MQTT_HOST` / `MQTT_PORT` | Broker 地址与端口，服务端默认 `localhost:1883`，需按环境修改 |
| `MQTT_USER` / `MQTT_PASSWORD` | Broker 认证信息，默认空 |
| `MQTT_TLS` | `1` 启用 TLS，默认 `0` |
| `GROUP_ID` / `DEVICE_ID` | 小组与设备标识，默认 `group_demo` / `board001` |
| `ACCESS_TOKEN` | HTTP API 共享邀请码，启动前必须设置 |
| `DATABASE` | SQLite 路径，默认当前工作目录下的 `faraway.db` |
| `HTTP_HOST` / `PORT` | Web 监听地址与端口，默认 `127.0.0.1:5000` |
| `WEATHER_CITY` / `WEATHER_LAT` / `WEATHER_LON` | 天气城市名（OLED 显示，ASCII 1–16 字符）与坐标，默认上海 |
| `WEATHER_TTL` | 天气缓存秒数，默认 `1200`，允许 900–1800 |

完整配置参考见 [server/.env.example](server/.env.example)。程序不会自动加载 `.env`，需在启动终端设置环境变量。小组与设备标识允许字母、数字、下划线及连字符，长度为 1–64。

服务重启后使用同一数据库路径即可保留历史；更换邀请码不会删除留言。

### 手机与跨地域访问

手机与电脑在同一局域网时，在启动前设置 `$env:HTTP_HOST = '0.0.0.0'`，手机浏览器访问 `http://电脑局域网IP:5000`，并允许所需的防火墙入站连接。

跨地域使用需要公网可达的 Web 服务和 Broker。当前启动方式为单进程 Flask 开发服务器，适用于本地课堂实验；公网部署需使用适当的 Web 服务部署方式，并配置 HTTPS、MQTT TLS、账号及 Topic ACL。公共 Broker 仅用于非敏感测试留言。

## 4. 配置与运行设备端

1. 为 ESP32-S3 安装对应的 MicroPython 固件。
2. 将 `firmware/config.example.py` 复制为 `firmware/config.py`，填写 Wi-Fi、Broker、小组及设备标识。两端的 Broker、`GROUP_ID` 和 `DEVICE_ID` 必须一致。
3. 按实物设置 `SCL`、`SDA`、`OLED_HEIGHT` 和 `OLED_ADDRESS`。启用 MQTT TLS 时，按 MicroPython 版本配置 `MQTT_SSL_PARAMS` 并验证证书设置。
4. 使用 VS Code/Pymakr 上传 `firmware` 中的 Python 文件至设备根目录，配置模板无需上传。
5. 设备联网后，通过 MicroPython REPL 安装驱动：

   ```python
   import mip
   mip.install('ssd1306')
   mip.install('umqtt.simple')
   ```

6. 先单独运行 `self_test.py`，记录串口扫描地址，并观察屏幕是否显示 `FARAWAY NOTES` 和 `OLED ready`。未找到配置地址时程序报错，需检查接线与地址。
7. 自检通过后运行 `main.py`，或重启设备自动运行主程序。通过网页发送 `Hello!`，观察接收、显示和回执。
8. 如需天气画面，在 `config.py` 中设置 `SERVER_URL`（如 `http://电脑局域网IP:5000`）和与服务端相同的 `ACCESS_TOKEN`，服务端启动前设置 `$env:HTTP_HOST = '0.0.0.0'`。`SERVER_URL` 为空时不获取天气，空闲画面保持原样。ESP32 官方固件通常自带 `requests`；串口提示找不到该模块时，在 REPL 运行 `mip.install('requests')`。

安装驱动需要网络，也可通过联网电脑使用 `mpremote mip install` 安装。仅上传设备所需脚本和驱动，不上传服务端虚拟环境。

留言每行 16 个字符，每 3 秒切换一页，至少展示 12 秒。全部页面写入成功且展示时间结束后才发送 `displayed` 回执，随后返回等待页面。网页约每 2 秒查询一次，最多轮询约 2 分钟，之后可点击刷新记录。

## 5. MQTT 联调与课堂演示

两端共用以下 Topic：

```text
iomt1/<GROUP_ID>/faraway/<DEVICE_ID>/down
iomt1/<GROUP_ID>/faraway/<DEVICE_ID>/up
```

`down` 承载留言，`up` 承载设备状态、回执和同步请求。下行使用 QoS 1，上行使用 QoS 0，均不保留消息。完整报文见 [接口与 MQTT 协议](docs/api-and-mqtt.md)。

MQTTX 连接同一个 Broker，订阅 `iomt1/<GROUP_ID>/faraway/<DEVICE_ID>/#`。也可在项目根目录使用独立调试工具；各终端需分别设置相同的 MQTT 环境变量：

```powershell
# 终端一：订阅消息，运行约 60 秒
.\.venv\Scripts\python.exe -m tools.mqtt_probe subscribe

# 终端二：发送 Hello 测试消息，并监听约 60 秒
.\.venv\Scripts\python.exe -m tools.mqtt_probe publish
```

独立工具直接发布的消息未写入服务端数据库，因此不出现在网页历史中。网页状态闭环需通过网页提交留言验证。

建议按以下顺序演示，并留存日志与屏幕照片：

1. 运行 OLED 自检，确认接线、地址和显示效果。
2. 在 MQTTX 订阅 Topic，通过网页提交 `Hello!`，确认下行消息和设备串口日志。
3. 观察 OLED 完成显示，再确认上行 `displayed` 和网页状态更新。
4. 关闭设备后通过网页留言，重新启动设备，验证补发。
5. 重启服务端，使用同一数据库路径，验证历史仍可查询。

`stored` 表示消息已入库，`displayed` 表示设备报告显示完成。Broker 发布确认不能代表屏幕显示；显示回执也不代表用户本人已阅读，实体效果需观察真实屏幕确认。

## 6. 测试与故障排查

在项目根目录运行：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q firmware server tools
```

自动化测试使用模拟 MQTT 传输及 OLED，覆盖接口校验、分页、去重、持久化和回执等逻辑，实体联调另行记录。

逐项实测步骤、通过标准及结果栏见 [当前版本功能验收清单](docs/acceptance-checklist.md)。

| 现象 | 排查方法 |
|---|---|
| 状态持续为 `stored` | 依次检查 Broker、两端小组/设备标识、下行 Topic、串口日志、OLED 和上行回执 |
| I²C 扫描无设备 | 检查供电、共地、SCL/SDA 及模块引脚 |
| 扫描成功但显示错位 | 核对控制器是否为 SSD1306，以及 `OLED_HEIGHT` 是否匹配 |
| 接口返回 400 | 昵称须为 1–16 个可打印 ASCII 字符，正文为 1–100 个；当前不支持中文、换行和控制字符 |
| 接口返回 401 | 检查网页邀请码与 `ACCESS_TOKEN` 是否一致 |
| 接口返回 429 | 同一设备相邻两次留言需间隔至少 1 秒 |
| 手机打不开网页 | 检查监听地址、电脑局域网 IP、网络及防火墙 |
| 天气接口返回 503 | 服务端尚未成功访问 Open-Meteo，检查电脑网络；失败后 60 秒内不重试 |
| 设备串口显示 `Weather failed` | 检查 `SERVER_URL`、`ACCESS_TOKEN`、服务端 `HTTP_HOST` 与防火墙；不影响留言 |
| 时光胶囊到时间未送达 | 到期后等待设备下一次同步（间隔约 30 秒）；网络重试、离线和队列积压会增加延迟 |
| 爱心提示缺少 `fill_rect` | 上传最新版 `display_manager.py`；已兼容仅提供 `pixel()` 的旧驱动，无需更换硬件 |
| 收到爱心却提示 `Expected text envelope` | 板端仍使用旧解析器；上传全部新版设备脚本并软重启，单独 `run main.py` 不会更新其依赖文件 |
| MQTT 初始化提示不接受 `ssl_params` | 非 TLS 连接使用更新后的 `firmware/main.py`，该路径不传入 SSL 参数；启用 TLS 时仍需核对所安装客户端的接口及证书配置 |

等待队列最多 16 条，去重缓存最多 64 条；每 30 秒请求同步，服务端每次最多补发 10 条。未进入队列的留言保留为 `stored`，后续同步继续尝试。缓存重启后丢失，当前不保证跨设备重启只显示一次。

主程序采用短轮询，但网络连接和部分报文读取仍可能短暂阻塞：Wi-Fi 连接等待上限 15 秒，连接后的 MQTT socket 读取超时为 2 秒。显示写入异常时程序停止且不发送完成回执，修复后重启可继续补发。

出现 Wi-Fi 连接错误时，先停止主程序，保持热点开启，使用实际串口运行独立诊断：

```powershell
.\.venv\Scripts\mpremote.exe connect COM3 soft-reset run tools/wifi_diagnostic.py
```

诊断脚本使用板上已上传的 `config.py`，重新启用 Wi-Fi 接口，输出固件信息、目标热点是否可见及连接状态；不输出密码。连接等待上限为 20 秒，期间持续观察连接结果，不因首次失败状态立即结束；不执行 MQTT 或 OLED 操作。热点名称需逐字匹配，包括直引号与弯引号的区别。成功出现 `Wi-Fi OK` 后，再运行主程序验证 MQTT。主程序会输出 Wi-Fi 和 MQTT 各阶段日志；Wi-Fi 失败后停用接口，下次重试时重新启用。

## 7. 项目结构与参考资料

| 路径 | 内容 |
|---|---|
| `firmware/` | 配置模板、自检、主程序、消息解析、显示管理与天气获取（`weather_client.py`） |
| `server/` | Flask 接口、配置、SQLite、MQTT、天气缓存（`weather.py`）、网页与静态资源 |
| `tests/` | API、固件逻辑、MQTT 服务、天气、时光胶囊与爱心测试 |
| `tools/mqtt_probe.py` | 独立 MQTT 订阅与发布工具 |
| `tools/wifi_diagnostic.py` | 板端 Wi-Fi 扫描、状态及连接诊断 |
| `docs/architecture.md` | 当前版本模块设计 |
| `docs/api-and-mqtt.md` | 当前 HTTP 与 MQTT 协议 |
| `docs/test-report.md` | 测试记录与人工验收步骤 |
| `IMPLEMENTATION_PLAN.md` | 概要设计、阶段规划及验收标准 |

课程参考项目为 [ESP32 客户端示例](https://github.com/SuibeAI/ESP32S3-DHT11_v2) 和 [Flask 服务端示例](https://github.com/SuibeAI/IoT_Dashboard_v2)。本项目沿用 MicroPython、Flask 与 MQTT 的技术路线，将温度采集场景调整为远程留言，无需 DHT11 等额外传感器。设备驱动通过对应软件包安装，实际配置使用本项目的网络及设备标识。

- [ESP32-S3 MicroPython 固件](https://micropython.org/download/ESP32_GENERIC_S3/)
- [概要设计与实施计划](IMPLEMENTATION_PLAN.md)
