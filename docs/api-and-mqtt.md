# 协议 M2

Topic：sc104/<GROUP_ID>/faraway/<DEVICE_ID>/down 和 /up。两端 client ID 独立，服务端随机后缀，板端硬件 unique_id。
命令 QoS1，retain=false；上行 QoS0，定期同步恢复业务回执。不把 Broker PUBACK 当作 displayed。

POST /api/messages，Authorization: Bearer <ACCESS_TOKEN>，JSON {"sender":"Friend","content":"Hello!"}，可选 device_id 必须等于配置。
返回201 {message_id,status:"stored",mqtt_queued:true/false}，队列成功不意味着硬件显示成功。
GET /api/messages?limit=20&offset=0：有鉴权的历史，limit 1–50。
GET /api/messages/<id>：有鉴权的单条状态，未知ID返回404。
错误统一 {error:{code,message}}；未授权401，格式400，1秒内再次发送429，过大413。
昵称1–16、内容1–100可打印ASCII；MVP不接收中文。

下行：{message_id,type:"text",created_at:UTC ISO8601,payload:{sender,content}}。
上行：{event:"displayed",message_id,device_id}；重连/定期 {event:"sync_request",device_id}。
M2 板端尚无校时，因此不发送虚假的 at；服务端使用接收时刻作为 displayed_at。
收到其他设备ID、其他Topic、非法JSON都不会更新状态。邀请令牌保护HTTP API；MQTT必须通过Broker账号/ACL保护。
其余天气/爱心/像素/配置/胶囊接口：Not implemented。
