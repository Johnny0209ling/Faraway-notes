# 同一热点访问留言网页 SOP

适用项目：Faraway Notes（远方来信）  
更新日期：2026-12-03
适用场景：一台 Windows 电脑运行网页服务，其他组员连接同一热点，通过手机或电脑浏览器发送留言。

本文整理当前交付版本的设备上传、网站启动、天气配置与同热点操作。本轮已获操作者完成确认；复现时仍按步骤检查当前串口、IP 和邀请码。暂不增加功能。

## 1. 分工与准备

| 角色 | 需要做的事 |
|---|---|
| 服务端电脑操作者 | 启动 Python 服务，提供电脑的局域网访问地址和邀请码，保持电脑联网、终端运行 |
| 其他组员 | 连接同一热点，在浏览器输入服务端电脑的地址，使用同一个邀请码发送留言 |
| 设备操作者 | 如需验证 OLED，保持 ESP32-S3 主程序运行，确保固件与服务端的 Broker、小组及设备标识一致 |

服务端电脑需要已有项目和 Python。其他组员只使用网页时，无需安装 Python，也无需各自启动一套服务。

## 2. 首次安装依赖

在服务端电脑的 PowerShell 中进入项目根目录。以下路径是占位示例，请换成实际项目位置：

```powershell
# 换成你自己的项目根目录
cd "C:\path\to\Faraway-notes"
```

如果尚未创建虚拟环境或安装依赖，执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r server/requirements.txt
```

已安装完成可跳过本节。

## 3. 配置并启动网页服务

在同一个 PowerShell 终端执行以下命令。本次配置示例沿用项目验收清单；如果实际开发板使用其他配置，必须一起调整。

```powershell
$env:MQTT_HOST = 'broker.emqx.io'
$env:MQTT_PORT = '1883'
$env:MQTT_TLS = '0'
$env:GROUP_ID = 'wen_test_1130_a7c9'
$env:DEVICE_ID = 'board001'
$env:HTTP_HOST = '0.0.0.0'
$env:PORT = '5000'

# 首次启动生成邀请码；已有有效邀请码时沿用。
if ([string]::IsNullOrEmpty($env:ACCESS_TOKEN) -or $env:ACCESS_TOKEN.Length -lt 16) {
    $env:ACCESS_TOKEN = [guid]::NewGuid().ToString('N')
}

# 输出邀请码，复制给本组参与测试的成员。
$env:ACCESS_TOKEN

.\.venv\Scripts\python.exe -m server.app
```

注意事项：

- `HTTP_HOST = '0.0.0.0'` 表示允许通过电脑的网络接口访问。项目默认只监听 `127.0.0.1`，其他设备无法通过该默认配置连接。
- `0.0.0.0` 是监听配置；组员浏览器应输入服务端电脑的实际局域网 IP。
- 程序不会自动加载 `.env`。`server/.env.example` 是配置参考，仍需在终端设置环境变量。
- Broker 如需认证，另设 `MQTT_USER`、`MQTT_PASSWORD`；如需 TLS，按实际 Broker 配置端口并设置 `MQTT_TLS='1'`。
- 保持终端运行，不要关闭窗口或让服务端电脑休眠。公共 Broker 仅发送非敏感测试文字。

## 4. 邀请码在哪里看

邀请码就是环境变量 `ACCESS_TOKEN` 的值。以上启动步骤中的 `$env:ACCESS_TOKEN` 会在服务启动日志之前输出一串 32 位字母和数字，复制这串字符即可。

网页服务本身不会自动打印邀请码。这里所说的“打印”是输出到 PowerShell 终端，不是打印到纸上，也不是 OLED 显示。

如果忘记复制，在**原来启动服务的终端**中按 `Ctrl+C` 停止服务，再执行：

```powershell
$env:ACCESS_TOKEN
.\.venv\Scripts\python.exe -m server.app
```

这样会沿用当前终端中的邀请码和其他配置。新开的终端通常拿不到原终端临时设置的环境变量；如果原窗口已关闭，需重新设置环境变量，并将 ACCESS_TOKEN 设置为板端已配置的值；若更换新值，先同步板端，再通知组员。

重新生成邀请码后，必须同步修改板端 `config.py` 的 `ACCESS_TOKEN` 并上传，否则天气接口返回401。网页与板端共用同一个服务端邀请码。已有板端配置时，启动前在当前终端用 `$env:ACCESS_TOKEN = Read-Host "输入与板端相同的邀请码"` 设置原值，不要重新生成。不要把真实邀请码提交到 Git。

## 5. 获取电脑 IP，分享正确的网址

在服务端电脑另开一个 PowerShell，执行：

```powershell
ipconfig
```

找到连接当前热点的无线网卡（本次名称为 `WLAN`），读取其 **IPv4 地址**。不要使用 WSL、虚拟网卡、VPN 网卡或已断开连接的网卡地址。

本次排查时，服务端电脑的 WLAN IPv4 地址为 `172.20.10.6`，因此地址对应如下：

| 地址 | 用途 |
|---|---|
| `http://127.0.0.1:5000/` | 服务端电脑自己访问 |
| `http://172.20.10.6:5000/` | 本次热点环境下，服务端电脑及同热点组员访问 |
| `0.0.0.0` | 服务监听配置，不作为发给组员的网址 |

**为什么朋友打不开 `127.0.0.1`？** 这个地址总是指向访问者自己的设备。朋友在手机上打开它，访问的是自己的手机，而不是运行项目的电脑。

重新连接热点、更换热点或换电脑后，IP 可能改变。每次联调重新确认地址，分享格式为 `http://电脑当前IPv4地址:5000/`，并使用 `http`。

## 6. 组员打开网页并发送测试留言

1. 连接与服务端电脑相同的热点。
2. 打开操作者提供的局域网网址，例如本次的 `http://172.20.10.6:5000/`。
3. 在“邀请码”输入框粘贴操作者提供的当前邀请码，避免带上空格或换行。
4. 昵称填写 `Friend`，留言填写 `Hello!`，点击“发送留言”。当前版本昵称和正文均需使用可打印 ASCII；昵称 1–16 字符，正文 1–100 字符。
5. 两次发送间隔至少 1 秒；多人共用同一设备也受此限制。
6. 观察状态，必要时点击“刷新记录”。刷新网页后需要重新填写邀请码。

| 页面状态 | 含义 |
|---|---|
| `stored` | 服务端已保存留言，等待设备显示 |
| `displayed` | 设备已上报显示完成；不表示对方已阅读 |

网页能打开、留言能保存与 OLED 能显示需要分别确认。若一直为 `stored`，检查开发板是否在线、MQTT 是否连接，以及服务端与固件的 `MQTT_HOST`、端口、`GROUP_ID`、`DEVICE_ID` 是否一致。详细硬件验收见 [当前版本功能验收清单](acceptance-checklist.md)。

## 7. 网页打不开时，按顺序排查

| 检查项 | 操作与判断 |
|---|---|
| 服务是否运行 | 确认原 PowerShell 仍在运行服务，且没有启动报错 |
| 本机能否访问 | 在服务端电脑打开 `http://127.0.0.1:5000/`；失败先查看终端错误，确认端口配置 |
| 监听是否正确 | 在另一个终端执行下方命令；预期有 `0.0.0.0:5000` 的 `LISTENING` 行。仅有 `127.0.0.1:5000` 时，按第 8 节重启 |
| 电脑能否访问局域网地址 | 在服务端电脑打开自己的局域网网址；失败时重新核对 WLAN IP 和监听配置 |
| 朋友使用的地址和网络 | 使用电脑当前 IP，确认双方在同一热点；测试时暂停可能改变路由的 VPN 或代理 |
| Windows 防火墙 | 电脑能打开、朋友打不开时，检查 Windows 安全中心 → 防火墙和网络保护 → 允许应用通过防火墙，确认运行项目的 `.venv\Scripts\python.exe` 获准通过当前网络配置文件。组织策略限制时联系管理员处理 |
| 热点设备互访 | 以上确认后仍无法互访，检查热点是否启用了客户端隔离；可换一个允许设备互访的 Wi-Fi/路由器再次测试 |

检查监听的命令：

```powershell
netstat -ano -p tcp | Select-String ':5000'
```

无需关闭整个防火墙。仅在本组可信网络中开放需要的 Python 服务。

如果网页已打开，但提交提示 `Invalid invitation token`，说明请求已到达服务端，接着核对邀请码；无需继续排查网页连接问题。

## 8. 已经能本机访问，只需开放同热点访问

如果服务已经运行，且原终端中的邀请码和 MQTT 配置有效，在该终端按 `Ctrl+C`，执行：

```powershell
$env:HTTP_HOST = '0.0.0.0'
$env:PORT = '5000'
.\.venv\Scripts\python.exe -m server.app
```

随后按第 5 节查 IP，将新网址发给组员。此操作沿用原终端的邀请码，无需重新生成。

## 9. 复现检查清单

本轮整体完成状态见测试报告；以下复现清单保留空框，供换电脑/换网络后的复测使用。

- [ ] 服务端启动无报错，5000 端口监听 `0.0.0.0`。
- [ ] 已复制当前邀请码，并告知组员。
- [ ] 已核对当前 WLAN IPv4 地址，分享局域网网址。
- [ ] 服务端电脑能打开网页。
- [ ] 至少一名组员通过同热点打开网页。
- [ ] 组员使用邀请码发送 `Hello!`，网页显示 `stored`。
- [ ] 如验证完整链路，OLED 实际显示留言，网页随后显示 `displayed`。

其余安装、硬件接线及固件上传步骤见 [项目 README](../README.md)。


## 10. 更新设备与天气配置

保留本地 config.py，不用新版模板直接覆盖。修改 WIFI_SSID/WIFI_PASSWORD 为当前热点；SERVER_URL 填电脑当前的局域网地址（如 http://192.168.1.10:5000），ACCESS_TOKEN 与服务端一致。热点更换后重新查电脑 IP；示例 IP 不是固定地址，也不是 ESP32 自己的 IP。真实 Wi-Fi 密码和邀请码不写进本文。

使用两个终端：一个运行板端日志，一个运行 Flask。两者均从项目根目录操作。板端串口通过下方命令确认，COM8 仅为本轮现场端口，其他电脑按实际替换：

```powershell
.\.venv\Scripts\python.exe -m pip install mpremote
.\.venv\Scripts\python.exe -m mpremote connect list
# 先在原开发板终端 Ctrl+C，释放串口；网站终端保持运行。
.\.venv\Scripts\python.exe -m mpremote connect COM8 fs cp .\firmware\config.py .\firmware\main.py .\firmware\self_test.py .\firmware\message_handler.py .\firmware\display_manager.py .\firmware\weather_client.py :
.\.venv\Scripts\python.exe -m mpremote connect COM8 soft-reset run .\firmware\main.py
```

`run main.py` 不会自动上传依赖，更新版本时必须上传上列配套脚本。若缺少 requests，用 mpremote 的 mip install requests 安装到板端；已有 ssd1306 和 umqtt.simple 无需为本次修复重刷固件。

服务端默认上海天气，配置 WEATHER_CITY/WEATHER_LAT/WEATHER_LON 可改城市；缓存默认1200秒。启动后应看到 MQTT connected 和 Weather updated，天气失败时检查电脑网址、邀请码、防火墙和电脑上游网络。

## 11. 当前功能操作与已解决问题

- 普通留言：送达时间留空，英文昵称/正文，发送后由 stored 更新为 displayed，正文至少展示12秒。
- 爱心：英文昵称，点击发送爱心，动画约6秒并回执；允许正文留空。
- 时光胶囊：填写英文留言，选择北京时间至少2分钟后；到期前封存，到期后经约30秒周期同步送达。网络重试与队列积压会延迟展示。可点击刷新记录查看状态。
- 互动展示结束后，已获取天气时恢复天气页。
- Expected text envelope：旧版解析器，上传完整配套脚本并软重启。
- SSD1306_I2C 缺少 fill_rect：使用本版 display_manager.py，已兼容仅提供 pixel 的旧驱动。

当前范围已冻结。NTP、像素画、中文、双城信息不作为本轮功能演示。
