# 接口与 MQTT 协议（M2）

## MQTT Topic 与传输策略

Topic：sc104/<GROUP_ID>/faraway/<DEVICE_ID>/down 和 /up。两端 client ID 独立，服务端随机后缀，板端硬件 unique_id。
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
天气、爱心、像素画、设备配置和定时留言接口尚未实现，规划见 [概要设计与实施计划](../IMPLEMENTATION_PLAN.md)。
