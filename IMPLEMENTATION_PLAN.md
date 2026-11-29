# Faraway Notes（远方来信）——交给 Codex 的项目实施任务书

> **用途**：本文件是可直接交给 Codex 执行的开发规格说明（需求 + 概要设计 + 实施路线 + 验收标准）。
>
> **当前状态**：这是开发计划，不代表代码已经完成或已经在实体 ESP32-S3 上测试通过。
>
> **项目目标**：基于**仅有的 ESP32-S3 开发板和 SSD1306 OLED 显示模块**，实现「网页远程留言 → MQTT → ESP32-S3 → OLED 显示」的完整闭环，并增加 NTP 时钟、RESTful 天气、远程爱心、像素明信片、定时留言等功能。

---

## 0. Codex 执行总指令（必须遵守）

你现在是本项目的主程序开发者。**请开始实际编写代码、创建项目文件和测试，而不是仅仅复述方案。**

1. 首先阅读以下老师提供的 GitHub 教学项目的 **README 和实际源码**，确认结构、依赖、引脚和 MQTT 用法，再动手实现；不能凭空假设其代码已具备我们的功能：
   - ESP32 客户端：<https://github.com/SuibeAI/ESP32S3-DHT11_v2>
   - Flask 服务端：<https://github.com/SuibeAI/IoT_Dashboard_v2>
2. **沿用老师的技术路线**：ESP32 端使用 **MicroPython**，网页服务端使用 **Python Flask**，数据通信使用 **MQTT**；天气通过 **RESTful HTTP API** 获取，时间通过 **NTP/SNTP** 同步。不要擅自换成 Arduino C++、FastAPI、WebSocket 或其他框架。
3. 老师的 MQTT 功能是**必选基础技术要求**，不是需要包装宣传的创新点。必须提供可独立验证 Topic 发布、订阅与显示回执的流程。
4. **现有硬件仅 ESP32-S3 + SSD1306 OLED**：没有 DHT11、按钮、触摸屏、蜂鸣器、彩屏、GPS、RTC 或额外传感器。**禁止把这些设备列为必需品**。
5. OLED 面板实体尺寸大约 **1.5 × 2.8 cm**。实际分辨率**尚未确认**，程序必须通过配置支持 `128×32` 和 `128×64`，默认按 `128×32` 小屏布局设计，但**不要把外形尺寸当成分辨率的确定证据**。老师示例当前使用 `128×64`。
6. 先完成**最小可运行闭环（MVP）**，再逐步增加创新功能。各阶段运行/测试通过后再开始下一阶段；如果缺少物理硬件或外网条件，完成代码、自动化测试和模拟验证，并明确说明硬件待实测，绝不假称通过。
7. 老师示例中的 Wi-Fi 账号、密码和公开 Broker 测试信息**不能直接作为本项目默认密钥提交**。将配置写到示例配置文件、环境变量或本地不提交 Git 的秘密配置文件。
8. 使用 Git 管理版本。每完成一个阶段就提交一次结构清晰的 commit，并写入 README 的完成情况及手动验证步骤（如果当前环境没有 Git 权限，则给出可执行的 Git 命令）。
9. 不要直接修改老师的原仓库；建立独立的 `faraway-notes` 项目，参考并在许可证允许范围内复用其代码，注明来源。若未确认许可证，避免直接整段复制受限制的代码。
10. **优先在 Windows + VS Code/Pymakr + ESP32 MicroPython 的环境下容易部署**；服务端在 Windows/macOS/Linux 可运行。尽量少用复杂云服务，第一步可本地部署和 MQTTX 调试。
11. 编写失败时要修复，不要用伪实现、全量 TODO 或未接通的按钮假装功能已经完成。对尚未实现的阶段明确标注 `Not implemented`。
12. 如果在实际仓库中已有文件或用户配置，先检查再修改，保留已有有效功能；优先进行最小、安全、可测试的改动。

### 首轮交付要求

**Codex 首先必须完成阶段 M0 + M1 + M2（硬件 OLED 自检、MQTT 连通性、网页远程英文留言显示）**，并提供实际产生的文件、操作指令、测试记录和已知限制。不能为了先做花哨功能而跳过基本联通。

---

## 1. 项目定位与价值

- **名称**：Faraway Notes / 远方来信
- **完整名称**：基于 ESP32-S3 的跨地域智能留言与实时信息交互系统
- **项目主题**：使用手机网页在异地发送文字、爱心、黑白像素画或定时祝福，经 MQTT 传递到桌面 OLED 终端；没有消息时显示时间及天气。
- **目标用户**：异地朋友、同学、家人。
- **核心价值**：在低成本、单色小屏的约束下，把远程数字信息转化为生活空间中可见的实体互动。
- **创新点（不要把 MQTT 本身写进去）**：①轻量化情感交互（文字/心跳/像素画）；②双城时空感知（时间、天气）；③时光胶囊（预约投递）。

### 课程考核与交付

- 源代码完整、使用 Git、结构清晰、注释合理；
- **概要设计**：系统架构、模块、接口、Topic 规范、数据结构、异常处理；
- **汇报 PPT**：背景、痛点、技术方案、功能展示、创新点、实际效果图或录制视频；
- **项目报告**：需求、方案、测试方法与实测结果；
- 必须让老师能看到 **MQTT Topic 的发布/订阅验证**。

---

## 2. 硬件与技术边界

| 项目 | 决定 | 说明 |
|---|---|---|
| 控制器 | ESP32-S3 | MicroPython 固件，使用板载 Wi-Fi |
| 显示器 | SSD1306 单色 OLED | 预计 I²C，需以实际模块引脚为准 |
| 分辨率 | 配置化：128×32 / 128×64 | 默认优先适配 128×32，运行前核对实物 |
| I²C | 老师示例使用 SCL=GPIO4、SDA=GPIO5 | 先 I²C 扫描，若无设备检查实物接线、电压和引脚 |
| OLED 地址 | 常见为 0x3C，不能写死假定 | 使用扫描结果并校验是否符合预期 |
| 固件语言 | MicroPython | 与课程示例一致 |
| MQTT | `umqtt.simple`（设备）+ `paho-mqtt`（服务端） | 必须验证双向 Topic |
| Web 服务器 | Flask | 与老师示例保持一致 |
| 前端 | HTML + CSS + JavaScript | 手机端响应式，不要求额外 App |
| 存储 | SQLite（第一版） | 持久化留言、状态和定时任务 |
| RESTful 天气 | Open-Meteo 或其他明确可用的天气 API | 由 Flask 适配/缓存，ESP32 HTTP GET 获取结构化数据 |
| 时间 | NTP/SNTP | ESP32 同步 UTC，按配置时区显示 |
| MQTT Broker | 支持配置地址、端口、用户名、密码和 TLS | 公共 Broker 仅限无敏感数据的课堂测试 |

**重要**：ESP32-S3 Wi-Fi 通信需要可访问的网络，实体板端测试需要实际 USB 连接和 MicroPython 固件。不要用电脑模拟运行证明 OLED 实物已经显示成功。

---

## 3. 系统架构与通信职责

```text
异地朋友的手机/电脑
    │
    │ HTTP POST /api/messages、/api/heart、/api/pixels 等
    ▼
Flask Web 服务器（HTML 页面 + REST API + SQLite）
    ├─ 消息验证、持久化、定时任务、天气缓存
    ├─ MQTT 发布互动事件 / 接收设备显示回执
    │       │
    │       ▼
    │   MQTT Broker
    │       │ 发布/订阅（学校要求）
    │       ▼
    │   ESP32-S3 MicroPython
    │       ├─ Wi-Fi 自动重连
    │       ├─ MQTT 消息接收/去重/回执
    │       ├─ OLED 页面切换、分页、动画
    │       ├─ NTP 同步时间
    │       └─ RESTful GET 天气 JSON（来自 Flask API）
    ▼
手机网页查看消息状态（stored / displayed）
```

职责边界：
- **MQTT**：设备实时接收文字、爱心和像素画；设备上传 `displayed` / `online` / `sync_request` 等事件；
- **RESTful**：浏览器提交消息、查询历史、配置城市；设备通过 HTTP GET 获取天气（满足 RESTful 需求）；
- **NTP**：设备校时，无须每秒请求服务器；
- **SQLite**：消息记录和定时投递的事实来源，不把 MQTT QoS 当成历史数据库；
- **OLED**：只显示，不需要在屏幕上输入，也不能假设可触摸。

---

## 4. 功能模块与优先级

| ID | 模块 | 最低实现内容 | 优先级 |
|---|---|---|---|
| F01 | Wi-Fi 与 OLED 自检 | 连接 Wi-Fi，I²C 扫描，显示 `Faraway Notes` / 设备状态 | P0 |
| F02 | MQTT 双向通信 | 订阅指令 Topic，收到消息，在上行 Topic 发布回执 | P0 |
| F03 | Web 留言 | 输入昵称和内容，提交并保存，转发至指定设备 | P0 |
| F04 | OLED 留言展示 | 新消息优先，短句完整显示，长句分屏或滚动 | P0 |
| F05 | NTP 时钟 | 日期、星期、时间；断网时本地计时，定时重校准 | P1 |
| F06 | RESTful 天气 | 按城市获取温度、天气状态（可选湿度），缓存和降级显示 | P1 |
| F07 | 远程心跳 | 网页发送爱心指令，OLED 展示黑白心跳动画 | P1 |
| F08 | 远程像素明信片 | 网页画 16×8 黑白点阵，编码通过 MQTT 下发并渲染 | P1 |
| F09 | 时光胶囊 | 网页设置未来日期时间，到点由服务器下发留言 | P2 |
| F10 | 双城时空 | 双方城市时间和天气的简洁轮播，服务器配置城市 | P2 |
| F11 | 消息离线补发 | 断网后重连、请求待展示消息、消息 ID 去重、显示回执 | P1（必须在最终版本具备） |
| F12 | 历史记录与管理 | 查看历史、消息状态、错误提示、简单邀请/鉴权 | P1 |

**不实施或不作为 MVP 前提**：DHT11 数据采集、按键互动、触摸操作、语音、图片全彩显示、AI 自动生成留言、微信小程序。先确保 P0 可运行。

---

## 5. MQTT Topic 与消息协议（统一定义，前后端不可各写各的）

### 5.1 Topic 命名

保留课程示例 `sc104/` 前缀的思路，并以**小组标识**和**设备 ID**防止不同组之间串台：

```text
sc104/<GROUP_ID>/faraway/<DEVICE_ID>/down    # Flask -> ESP32，所有显示指令
sc104/<GROUP_ID>/faraway/<DEVICE_ID>/up      # ESP32 -> Flask，状态/显示回执/同步请求
```

- `<GROUP_ID>`、`<DEVICE_ID>` 均为配置值（例如 `group_demo`、`board001`），**不用**老师示例的 `0000` 原样正式部署。
- 服务器和设备 MQTT client id 必须独立且唯一，避免互相挤掉连接。
- 课堂测试时可用 `broker.emqx.io`，但只能使用非敏感测试内容；真实使用需启用独立账号、ACL、TLS/认证，不把私人留言发到公开无保护 Topic。
- 建议消息命令采用 **QoS 1**（在设备库支持时），回执可用 QoS 1。要处理可能重复投递的情况。
- `retain` 默认 **False**，禁止重连后无限重复展示最后一条旧留言。

### 5.2 下行消息：统一 JSON Envelope

所有指令共享字段：`message_id`、`type`、`created_at`、`payload`。`created_at` 使用 UTC ISO 8601，数据体尽量短小，避免超出 MicroPython 设备内存。

**文字留言**：

```json
{
  "message_id": "m_1001",
  "type": "text",
  "created_at": "2026-11-23T02:23:00Z",
  "payload": { "sender": "Friend", "content": "Hello!" }
}
```

**远程心跳**：

```json
{
  "message_id": "m_1002",
  "type": "heart",
  "created_at": "2026-11-23T02:23:01Z",
  "payload": { "sender": "Friend", "style": "pulse" }
}
```

**像素明信片**（第一版固定 **16×8=128 像素**，二进制按行打包为 16 字节，再编码为 32 个十六进制字符）：

```json
{
  "message_id": "m_1003",
  "type": "pixel",
  "created_at": "2026-11-23T02:23:02Z",
  "payload": { "sender": "Friend", "width": 16, "height": 8, "encoding": "mono1_hex_row_major_msb", "data": "0000183c7effff7e3c18000000000000" }
}
```

> Codex 必须写一个编码/解码单元测试：网页像素阵列 -> hex -> ESP32 解码 -> 对应像素坐标。校验长度、编码名、宽高和非法字符。示例图案本身不代表已实测。

**设备上行回执**：

```json
{
  "event": "displayed",
  "message_id": "m_1001",
  "device_id": "board001",
  "at": "2026-11-23T02:23:04Z"
}
```

**设备重连补拉**：

```json
{
  "event": "sync_request",
  "device_id": "board001"
}
```

服务器收到 `sync_request` 后，根据 SQLite 的消息状态有界地补发尚未 `displayed` 的消息，设备做 ID 去重，已成功显示的消息不应无限重复播放。

### 5.3 MQTT 到底如何证明成功？

需要分别验证三个层次：

1. **MQTT 发布/订阅成功**：MQTTX（或 `mosquitto_sub`）订阅下行 Topic，能看到 Flask 发出的消息，ESP32 设备日志也能看到该消息；
2. **设备实际显示成功**：ESP32 调用 `oled.show()` 完成显示后向上行 Topic 发送 `displayed` 事件；
3. **服务器更新状态**：Flask 收到并保存回执，网页由 `stored` 更新为 `displayed`。

**注意**：MQTT Broker 的发送确认 ≠ OLED 显示成功；`displayed` 也 ≠ 用户本人已阅读。禁止把仅收到 MQTT ACK 夸大为“朋友已读”。

---

## 6. RESTful API 定义（Flask）

| HTTP | 路径 | 功能 | 验证要求 |
|---|---|---|---|
| `GET` | `/` | 留言网页首页 | 适配手机端 |
| `POST` | `/api/messages` | 创建文字留言、保存并发布 MQTT | 字数限制、限流、验证目标设备/邀请码 |
| `POST` | `/api/heart` | 创建心跳事件、发布 MQTT | 类型校验、限流 |
| `POST` | `/api/pixels` | 创建像素明信片、发布 MQTT | 点阵尺寸与编码验证 |
| `GET` | `/api/messages` | 获取获授权的历史消息 | 分页、保护隐私 |
| `GET` | `/api/messages/<id>` | 查询消息状态 | 不暴露他人消息 |
| `GET` | `/api/device/weather` | ESP32 获取缓存后的简化天气 JSON | 缓存、超时/错误处理 |
| `GET` | `/api/device/config` | ESP32 获取当前城市、时区、页面配置 | 设备鉴权 |
| `POST` | `/api/capsules` | 创建定时留言 | 未来时间校验，P2 |

统一 JSON 错误格式：

```json
{"error": {"code": "INVALID_MESSAGE", "message": "Content is too long"}}
```

**推荐输入约束**（可按 OLED 实际分辨率微调）：昵称最多 16 个 Unicode 字符，留言最多 100 个 Unicode 字符；前端显示发送状态，超长留言在 OLED 上分页，不强行塞到一屏。

### 天气来源与数据

- 优先使用 Open-Meteo 文档：<https://open-meteo.com/en/docs>。
- Flask 定期或按需获取温度、相对湿度、天气代码，**缓存 15–30 分钟**，避免每次 OLED 刷新都访问第三方 API。
- ESP32 每 15–30 分钟访问一次 `/api/device/weather`，响应尽量精简：

```json
{
  "city": "Shanghai",
  "temperature_c": 18.0,
  "humidity_pct": 62,
  "weather_code": 3,
  "updated_at": "2026-11-23T02:15:00Z"
}
```

- 这里的数值是**接口格式示例，不是真实天气**。
- 请求失败时显示最近一次缓存值并标记过期；从不伪造温湿度传感器读数。
- 若 MicroPython HTTPS 访问遇到内存或证书问题，**优先让 Flask 后端请求外部 HTTPS 天气 API，再向设备提供轻量接口**。本地 HTTP 可以用于封闭实验网络，但跨公网的正式方案必须评估认证和 TLS。

### NTP 时间

- 使用 MicroPython 的 `ntptime`/SNTP（以实际固件可用模块为准）。
- 定期重新同步，而不是每秒请求网络；设备用本地时间增量更新 OLED。
- 默认时区可以配置为 `Asia/Shanghai`，但不要把 UTC+8 写死到所有双城时间计算中；双城时区由服务端计算/提供，考虑夏令时。

---

## 7. SQLite 数据与状态模型

请实现 SQLite schema 和最简单的初始化脚本（迁移可以先用 `schema.sql`）。

建议实体：

```text
devices(
  device_id PRIMARY KEY,
  device_name,
  token_hash,
  city,
  timezone,
  last_seen_at
)

messages(
  message_id PRIMARY KEY,
  device_id,
  message_type,       -- text / heart / pixel
  sender,
  payload_json,
  status,             -- stored / displayed
  created_at,
  displayed_at,
  scheduled_at NULL   -- 时光胶囊 P2
)

message_events(
  event_id PRIMARY KEY,
  message_id,
  device_id,
  event_type,
  created_at
)
```

关键行为：
- **先落库再发 MQTT**，确保设备暂时离线也不会丢掉业务记录；
- `stored` 指服务器已存入数据库，`displayed` 指设备上报显示事件；
- `displayed` 回执应幂等，重复收到不会生成重复效果；
- 断线恢复后发送 `sync_request`，服务器查询并补发最多 N 条未展示消息，避免一口气将大量历史消息塞到 OLED；
- 定时留言在 `scheduled_at` 到达前绝不能下发。P2 实现时需防止 Flask debug 模式启动重复调度器；
- 云平台若没有持久磁盘，**不能认为 SQLite 在重启或重新部署后一定保留**。本地先验证，正式部署选择持久化服务或可靠数据库。

---

## 8. SSD1306 交互与显示规范

### 8.1 页面及切换

| 页面 | 内容 | 触发 |
|---|---|---|
| `HOME` | 大号时间、简短天气、联网状态 | 默认/消息展示结束 |
| `WEATHER` | 城市、温度、湿度、天气图标/文字 | 定时轮播 |
| `MESSAGE` | 发送者、短消息/分页内容 | MQTT `text` 消息 |
| `HEART` | 像素爱心放大/缩小（数帧） | MQTT `heart` 消息 |
| `PIXEL` | 按像素矩阵绘制黑白图案 | MQTT `pixel` 消息 |
| `OFFLINE` | 连接异常/重试中 | Wi-Fi/MQTT 断开 |

基本规则：
1. 一屏只突出一个功能；新留言优先于普通时钟/天气轮播；
2. 默认首页持续显示时间，天气详情每隔 30–60 秒短暂展示；
3. 普通留言展示约 10–15 秒，长消息自动分页或滚动；
4. 禁止主循环中 `time.sleep(10)` 阻塞 MQTT 和时钟刷新；使用短轮询 + 基于 `ticks_ms()` 的任务调度、或在兼容的情况下使用 `uasyncio`；
5. 不要高频全屏重绘；减少 SSD1306 长时间固定高亮区域，可实现微位移或定时息屏；
6. 128×32 布局优先，128×64 可显示更多行。正确处理字体宽度与折行。

### 8.2 中文显示：明确分阶段

- **MVP 第一版允许先实现 ASCII 英文**，例如 `Hello!`，以验证从网页到 OLED 的实际链路。
- 中文是最终要求，但 MicroPython 默认 `ssd1306.text()` 不支持任意中文字形。Codex 需要研究并实现**精简中文点阵字库/字模渲染**，至少覆盖演示常用汉字，或提供可扩展的中文字库机制。
- 不允许把 UTF-8 中文直接传给不支持中文字形的 `oled.text()` 后声称中文已完成；不支持的字符要有明确的降级策略，且不能导致崩溃。

### 8.3 像素画

- 网页编辑器固定 16×8 网格（每格开/关），发送前按约定二进制打包成 32 位十六进制字符字符串；
- OLED 将网格居中放大绘制，例如每个逻辑点映射为 3×3 或 4×4 物理像素，依据屏幕分辨率选择；
- 端到端校验编码长度、正确解码、坐标方向（行优先、MSB 在前）和无越界绘制。

---

## 9. 推荐项目目录（Codex 可根据真实代码微调）

```text
faraway-notes/
├── README.md                  # 从零搭建、启动、联调、故障排查
├── IMPLEMENTATION_PLAN.md     # 本任务书副本
├── .gitignore
├── docs/
│   ├── architecture.md        # 架构和模块
│   ├── api-and-mqtt.md        # RESTful 和 Topic 协议
│   ├── hardware.md            # 接线、扫描、分辨率确认
│   ├── test-report.md         # 测试与真实硬件验证状态
│   └── demo-script.md         # 汇报与录屏讲解步骤
├── firmware/
│   ├── main.py                # ESP32 入口
│   ├── config.example.py      # 板端可复制的配置模板
│   ├── wifi_manager.py
│   ├── mqtt_manager.py
│   ├── display_manager.py
│   ├── message_handler.py
│   ├── weather_client.py
│   ├── time_service.py
│   ├── fonts/                 # 中文点阵/精简字库（后续）
│   └── lib/                   # SSD1306/umqtt 所需依赖
├── server/
│   ├── app.py                 # Flask 路由
│   ├── mqtt_service.py        # 发布与订阅/回执
│   ├── db.py                  # SQLite 存储
│   ├── schema.sql
│   ├── weather_service.py     # 天气 API 访问和缓存
│   ├── config.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/style.css
│       └── js/app.js          # 留言交互与像素编辑器
├── tests/
│   ├── test_api.py
│   ├── test_message_protocol.py
│   ├── test_pixel_codec.py
│   └── test_recovery.py
└── tools/
    ├── mqtt_publish_test.py
    └── mqtt_subscribe_test.py
```

**目录不是死规定**：结构清楚、可以实际运行比文件数量更重要。MVP 无须一开始就创建全部空文件，也不要为了满足目录而留下无法运行的占位文件。

---

## 10. 分阶段执行路线（按顺序实现）

### M0：仓库审阅、环境准备和硬件检查

**任务**
- 读取两个老师示例仓库 README、`main.py`、`ssd1306.py`、`app.py`、`mqtt_client.py`、`requirements.txt`；
- 识别课堂默认 Broker、Topic、I²C 引脚、屏幕分辨率，并区分“示例已实现”和“本项目要新增”；
- 建立新 Git 项目、服务端虚拟环境说明、设备端配置模板；
- 删除所有 DHT11 依赖，不需要传感器数据；
- 写最小 `i2c_scan` 或开机自检，发现 OLED 后展示 `FARAWAY NOTES`；
- 若无法接触实体板，在文档标记 `HARDWARE_UNVERIFIED`，不阻塞电脑端开发。

**验收**：有清晰项目结构、配置步骤、OLED 检查脚本、不会把无线密码提交 Git。

### M1：MQTT Topic 双向连通（课程要求，必须先做）

**任务**
- ESP32 连接 Wi-Fi、MQTT Broker，订阅 down Topic；
- Flask/Python 测试发布 JSON 文本消息；
- 设备将接收到的消息打印到串口，并向 up Topic 发布 `displayed`（真正 OLED 展示后再发）或调试阶段发布单独的 `received` 事件；
- 提供 MQTTX / Mosquitto CLI 的连接、订阅、发布验证方法；
- 提供离线、超时、重连以及客户端 ID 唯一性处理。

**验收**：能清晰区分“Broker 已收到”“ESP32 已接收”“OLED 已显示”，并记录 Topic、负载及日志。

### M2：网页发 Hello → OLED 显示 Hello（**首轮核心交付**）

**任务**
- 开发 Flask 网页：昵称、留言输入框、发送按钮、结果提示；
- `POST /api/messages` 校验数据、SQLite 记账、发布 MQTT；
- ESP32 从下行消息解析 `text` 并显示 `Hello!`，自动切回首页；
- `displayed` 上报给服务端后网页能查询状态；
- 最小模拟测试：Flask API 测试 + MQTT 发布/订阅伪客户端/本地 Broker（如可用）。

**验收**：有完整可复现的部署步骤；在真实硬件可用时能进行端到端实测，未测部分明确标注。

### M3：时钟 + 天气 RESTful API + OLED 多页面

**任务**
- `ntptime` 校时，显示当前年月日、星期、时钟；
- 服务端请求并缓存第三方天气 API；
- ESP32 使用 HTTP GET `/api/device/weather` 定期获取精简 JSON；
- 实现 `HOME/WEATHER/MESSAGE/OFFLINE` 的非阻塞页面调度；
- 适配 128×32 和 128×64 两种分辨率。

**验收**：消息打断天气显示后能够恢复时钟；网络错误不导致无限重启或界面冻结。

### M4：远程心跳 + 像素明信片

**任务**
- 网页添加爱心按钮、16×8 像素编辑器；
- 使用同一 MQTT down Topic，通过 `type` 分发不同指令；
- OLED 实现心跳帧动画、像素图案居中展示；
- 编写黑白点阵打包/解包、非法数据和边界测试。

**验收**：消息种类互不串台，心跳和像素画不依赖额外硬件。

### M5：持久化增强、中文显示、时光胶囊和双城时空

**任务**
- 中文字体解决方案及分页渲染；
- 断线后重连 `sync_request`、未展示消息补发、去重；
- 到时才投递的时光胶囊（考虑服务端重启、重复投递）；
- 双城天气/时差页面（考虑夏令时）；
- 加入基本访问控制/限流，完善异常处理。

**验收**：有实际测试日志，特别是重连补发、中文展示和定时投递。

### M6：课程交付整理

**任务**
- README（环境配置、设备刷写与上传、服务器运行、MQTTX 联调、常见错误）；
- 概要设计文档（含整体架构图、Topic/接口、数据库、页面状态机）；
- 测试报告（包括成功、失败、尚未实测项目）；
- PPT 内容提纲（背景、设计、功能、技术、创新、实物演示）；
- 明确适合录制的 60–90 秒演示脚本：时钟/天气 → 手机留言 → OLED 展示 → 回执 → 爱心/像素画 → 离线恢复。

**验收**：陌生同学按照 README 可以搭建；没有源码与说明不一致的情形。

---

## 11. 工程规范与测试要求

1. **代码规范**：Python 变量与函数名清晰，模块职责明确，必要处中文/英文注释，捕获实际可能出现的异常；不能出现死循环快速重连占满 CPU。
2. **版本兼容**：注意 `paho-mqtt` 新版本回调 API 与老师旧代码可能不兼容；根据 `requirements.txt` 和选定版本正确实现、锁定依赖并测试。
3. **设备资源**：在 RAM、网络断连、字库大小和 OLED I²C 总线速率约束下设计；消息长度有上限；输入必须验证。
4. **测试分层**：`pytest` 测 Flask 路由、协议解析、SQLite、定时逻辑、像素编解码；MQTT 有本地 Broker 时做集成测试；实体板端另做人工验收。
5. **不虚报**：无法实际连上 Broker、真实 OLED、外网天气接口时，明确写“待硬件联调”，不能把本地 mock 测试写成真实硬件验证。
6. **配置安全**：`.env`、`config.py` 的实值文件不进 Git；只提交 `.env.example` 和 `config.example.py`，避免老师样例中出现的明文 Wi-Fi 凭证被继续传播。
7. **安全与隐私**：课堂公共 MQTT Broker 只允许无敏感测试留言。公网环境至少采用随机性足够的设备身份、受限 Topic/ACL、访问限制及传输加密方案。
8. **稳健性**：断线自动重连，恢复后重新订阅、同步未展示消息；消息 `message_id` 幂等；服务器存储不依赖内存中的全局变量。
9. **演示可用性**：若云端部署涉及收费、睡眠机制或数据丢失风险，优先提供课堂局域网 + MQTT Broker 的可验证方案，再给出公网部署可选方案。跨地域功能需要真正的公网可访问服务，不能把 `localhost` 说成远程可用。

### 验收清单

- [ ] ESP32-S3 可连接 Wi-Fi
- [ ] SSD1306 I²C 扫描成功，分辨率与引脚已核实
- [ ] MQTT Broker 可以成功连接
- [ ] MQTTX 订阅到服务端发出的指定 Topic
- [ ] ESP32 正确接收并解析消息
- [ ] OLED 实际显示英文 `Hello!`
- [ ] ESP32 发送 `displayed` 回执，后端状态更新
- [ ] Flask 网页能发送新留言并展示反馈
- [ ] SQLite 保存的消息在重启后仍存在（本地持久化存储）
- [ ] 时钟经 NTP 校准且断网时不立即停摆
- [ ] RESTful 天气数据能够正确解析与缓存
- [ ] OLED 页面能够在消息到来时切换
- [ ] 爱心动画和 16×8 像素画显示正常
- [ ] 断网恢复后能够补发未展示消息
- [ ] 中文按已选字库策略可显示（若本阶段完成）
- [ ] 时光胶囊按计划投递（若本阶段完成）
- [ ] README、概要设计、测试报告和演示脚本齐全

---

## 12. 首次执行后 Codex 必须反馈的格式

请在每次完成一个阶段后汇报：

1. **本次真正完成了什么**：对应 M0/M1/M2/... 功能和具体文件；
2. **变更文件树**：列出核心源码位置；
3. **怎么运行**：服务端命令、固件文件上传/设备重启步骤、配置点；
4. **测试证据**：运行过的测试命令与结果，MQTT Topic 检验方法；
5. **尚未验证什么**：硬件、网络、外部服务与安全风险；
6. **下一阶段任务**：不超过三项，按优先级列出。

**不要只产出一篇“计划”；本任务书的目的就是驱动实际编码与持续验证。**

---

## 13. 源项目与必要参考

- 老师 ESP32 客户端示例：<https://github.com/SuibeAI/ESP32S3-DHT11_v2>
  - 原项目使用 `network.WLAN`、`umqtt.simple.MQTTClient`、`ssd1306`、`I2C(0, scl=Pin(4), sda=Pin(5))`；原逻辑还包括没有现有硬件支持的 DHT11，**必须移除**。
  - 示例使用约 10 秒循环，需改为可以处理 MQTT 和页面刷新的非阻塞调度。
- 老师 Flask 服务端示例：<https://github.com/SuibeAI/IoT_Dashboard_v2>
  - `app.py` 是 Flask 页面与接口入口；`mqtt_client.py` 负责订阅/发布，示例仍留有 MQTT TODO；
  - 本项目应将“设置温度”业务改为“发送留言、爱心和像素画”。
- MicroPython ESP32-S3 固件：<https://micropython.org/download/ESP32_GENERIC_S3/>
- Open-Meteo 文档：<https://open-meteo.com/en/docs>

**终点标准：不是只把消息发到 Topic，而是让用户能够真实从手机网页发消息、通过云端 MQTT 抵达 ESP32、在 SSD1306 上显示，并能通过回执和日志证明整个闭环。**
