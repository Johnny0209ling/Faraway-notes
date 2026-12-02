# 当前交付版本接口与 MQTT 协议

本轮接口范围冻结：文字留言、历史/状态查询、天气、爱心、时光胶囊。像素画和设备配置接口不在本轮交付范围。

## MQTT Topic 与传输策略

Topic：iomt1/<GROUP_ID>/faraway/<DEVICE_ID>/down 和 /up。两端 client ID 独立，服务端随机后缀，板端硬件 unique_id。
命令 QoS1，retain=false；上行 QoS0，定期同步恢复业务回执。不把 Broker PUBACK 当作 displayed。

## HTTP API

`GET /` 返回留言网页。所有 `/api/` 接口需要请求头 `Authorization: Bearer <ACCESS_TOKEN>`。

POST /api/messages，JSON {"sender":"Friend","content":"Hello!"}，可选 device_id 必须等于配置。
返回201 {message_id,status:"stored",mqtt_queued:true/false}，队列成功不意味着硬件显示成功。
GET /api/messages?limit=20&offset=0：有鉴权的历史，limit 1–50。
GET /api/messages/<id>：有鉴权的单条状态，未知ID返回404。
错误统一 {error:{code,message}}；未授权401，格式400，1秒内再次发送429，过大413。
昵称1–16、内容1–100可打印ASCII；MVP不接收中文。

## MQTT 报文与回执

下行：{message_id,type:"text",created_at:UTC ISO8601,payload:{sender,content}}。
上行：{event:"displayed",message_id,device_id}；重连/定期 {event:"sync_request",device_id}。
M2 板端尚未校时，回执不携带 at；服务端使用接收时刻作为 displayed_at。
收到其他设备ID、其他Topic、非法JSON都不会更新状态。邀请令牌保护HTTP API；MQTT必须通过Broker账号/ACL保护。
像素画和设备配置接口尚未实现，规划见 [概要设计与实施计划](../IMPLEMENTATION_PLAN.md)。

## 天气、时光胶囊与远程爱心

以下接口同样需要邀请码请求头，错误格式与留言相同；创建爱心和胶囊受同一设备提交间隔限制，天气 GET 使用服务端缓存与上游失败重试策略。

GET /api/device/weather：返回服务端缓存的 Open-Meteo 天气 `{city,temperature,humidity,weather_code,summary,updated_at,stale}`，供设备空闲画面使用。缓存默认 1200 秒；上游失败时返回旧缓存并 `stale:true`；从未取得数据时返回 503 `WEATHER_UNAVAILABLE`。城市与坐标由 `WEATHER_CITY`、`WEATHER_LAT`、`WEATHER_LON` 配置，默认上海。

POST /api/capsules，JSON {"sender":"Friend","content":"Open me","deliver_at":"2026-12-25T08:00:00+08:00"}。`deliver_at` 必须为带时区的 ISO 8601，范围为 1 分钟后至 365 天内，内容规则同留言。返回201 {message_id,status:"stored",scheduled_at}，`scheduled_at` 为 UTC。创建时不发布，到期后由设备 sync_request 下发，在线、网络正常且无队列积压时，通常在到期后下一次同步送达（同步间隔约 30 秒）；离线、重试与排队会增加延迟。未到期时历史与单条查询返回 `sealed:true`，`payload_json` 仅含 sender；到期后 `sealed:false`。

POST /api/heart，JSON {"sender":"Friend"}，可选 `style`，目前仅支持 `pulse`。返回同 POST /api/messages。下行报文 `type:"heart"`，`payload:{sender,style}`；设备动画结束后同样上报 displayed。
