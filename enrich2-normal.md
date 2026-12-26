# 普通档免费生图新源深挖（enrich2-normal）

核查日期：2026-12-26。范围：①免注册免 Key 直连 API ②注册免绑卡量大 API ③一次性大额赠送（$5+ 或 500 张+）。
已排除派单名单全部已有源；另核 `providers.json`，Perchance、Civitai、PixAI 已在池中，不计新增。
等级口径：A=官网明示+本机实测；A-=官网明示未实测（需注册）；B=官网明示核心条款、关键数字靠第三方转述；B-=核心数字未证实；观察=不满足三类门槛但值得留档。

## 结论

- **新增 6 个**（严格免绑卡 5 个 + 需验卡 1 个 deAPI）。
- **实测通 1 个**：GrexLabs（免注册 curl 直打，证据图 `examples/test-grexlabs.jpg`）。
- 前三推荐：①商汤 SenseNova（量最大）②GrexLabs（唯一免注册直连实测通）③VModel（$10 免绑卡一次性）。

## 候选表（计入新增）

| 源 | 类别 | 免费额度 | 绑卡 | 公开 API 端点 | 成人政策 | 等级 |
|---|---|---|---|---|---|---|
| GrexLabs | ①免注册直连 | 匿名 100 次/天/IP，60 次/分（官网 image-api 页，2026-12-25 抓取）；注册另送 $5 | 否 | `POST https://www.grexlabs.in/api/v1/images/generations`，模型 auto/flux/flux-dev/turbo/fast/quality | 条款仅禁 illegal/harmful/abusive/deceptive，未单列成人内容（官网 terms，2026-12-24 抓取）；上游各自审核，未实测成人题材 | A（实测通） |
| 商汤 SenseNova 日日新 | ②注册量大（手机号注册，非邮箱） | 公测免费：sensenova-u1.5-lite 每 5 小时 1,500 次请求，watermark=false 公测期无水印，最高 4K（商汤官网公告 2026-08-25） | 否（第三方实操文 2026-09-02 称不绑卡不充值） | `POST https://token.sensenova.cn/v1/images/generations`，Bearer Key，OpenAI 兼容；编辑 `/v1/images/edits`；返回 URL 24 小时有效须转存 | 严：用户协议明禁淫秽色情及性暗示内容，违者永久封禁（platform.sensenova.cn 协议，2024-11-30 版） | A- |
| VModel | ③一次性赠送 | 新账号 $10 free API calls，credits 不过期（官网首页，多家第三方 2026-11 核到；免绑卡为第三方转述） | 否（第三方转述，官网未明示） | `POST https://api.vmodel.ai/api/tasks/v1/create`，Bearer Key + model version hash；模型含 Seedream、Nano Banana 等；试衣 $0.12/次、换装 $0.06/次，普通文生图单价未核到 | 未找到官网明文；第三方称有 NSFW 过滤、内衣类请求可能被拦。按普通档用 | B+ |
| Magic Hour | ②邮箱注册量大 | 注册送 free credits 免绑卡（官网 API 页 2026-12-25 抓取）；数量官网未公布，第三方称 300–400 + 每日 100（最多领 7 次）；FLUX Schnell/Klein/Z-Image Turbo 免费档 640px、5 credits/张 | 否（官网明示） | `POST /v1/ai-image-generator`（docs.magichour.ai），轮询 image-projects；免费档仅部分模型、640px，1K/2K 需付费解锁 | 禁：条款明文不得用 adult content 创作（2026-12-18 修订版） | B |
| NavyAI | ②注册量大（Discord 登录） | 免费计划 150,000 tokens/天、20 RPM（官网 Discord 及多家清单 2026-12 核）；生图模型 flux.2-klein、p-image（倍率 1）、nano-banana-2/2.1（倍率 10）为非 premium，2026-12-26 本机 `GET /v1/models` 实查；**单张扣多少 token 未查清，张数未证实** | 否 | `POST https://api.navy/v1/images/generations`，轮询 `GET /v1/images/generations/:id`；须带显式 User-Agent | 未找到官网明文 | B- |
| deAPI（有条件） | ③一次性赠送 | 验卡后送 $5，30 天有效；免费账号 100 张/天、3 RPM；FLUX.2 Klein 1024² $0.0037/张≈1,361 张，FLUX.1 Schnell 768² $0.0019/张（官网落地页 2026-12-25 抓取） | **是，须验卡**（不扣款）——不符合免绑卡，单列 | `POST /api/v2/images/generations`（deapi.ai） | 未核到官网明文 | A-（条款官网明示，卡门槛降级） |

## 实测证据

### GrexLabs（通）
2026-12-26 本机 curl，无 Key 无注册：
```bash
curl https://www.grexlabs.in/api/v1/images/generations \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"a single red apple on a white background, studio photo","model":"auto","n":1,"size":"1024x1024"}'
```
HTTP 200，约 21.5 秒，返回 provider="a0"，实际出图 512×512（请求 1024 未兑现）。证据图 `examples/test-grexlabs.jpg`（12,056 字节）已亲眼验收：白底红苹果，无可见水印。
风险：`auto` 上游链 AI DRAW → freeapi → a0 → seinari，其中 freeapi 即已排除的 PixelSter，上游重叠、稳定性与限速口径官网内部不一致（另有页面称 free 模型 unlimited，与 image 页 100/天冲突，以 image 页为准、实测只验证了能出图）。

### Kavel（不通，剔除）
匿名额度接口返回 remaining:5，但按官方参数提交生图后服务端明确拒绝：免费运行只允许浏览器，脚本/API 须自备 Key。不符合①，未尝试伪造浏览器头绕过。

### Api.Airforce（剔除）
2026-12-26 本机 `GET /v1/models`：663 个模型中生图模型 11 个全部 paid_only，免费+生图为 0。免费档只有文本。

### NavyAI 模型表（部分实测）
`GET https://api.navy/v1/models` 免 Key 返回 115 个模型，生图 8 个，其中 4 个非 premium（见上表）。未注册，未验证免费档实际扣费。

## 观察档（不计新增）

- **Bria**：官网定价页明示 Free 档 100 free generations、免绑卡、10 次/分、全模型 API/MCP/SDK（2026-12-25 抓取）；Fibo $0.032/张。量太小，不够②③门槛。成人政策：内容指南禁 pornographic，训练数据无 NSFW。端点见 docs.bria.ai，未逐个核。
- **AIFreeForever / Wispvue(flux3klein.org) / Seinari**：免注册网页生图（Wispvue 每天 3 张 1K），无公开 API，不算①。Seinari 条款明禁性内容/裸体，带不可见水印。
- **Realastic AI**：邮箱验证 100 credits/7 天，约 8–33 张，量小。CometAPI 约 $0.1、ToAPIs $1、Muart 10 credits、Atlas Cloud 金额不公开，均太小剔除。
- **FluxNote**：免费 100 credits/月但官网定价页称 API 从 Pro 起，营销页与定价页冲突，按定价页剔除。
- **ImagineArt**：每天 1 credit 量小；**Kling 国际版**约 66 credits/月带水印、API 独立付费；**Runway** 一次性 125 credits 约 15–25 张、API 无免费档。均剔除。

## 剔除理由（查清无免费生图档，2026 年 9–12 月官网/多源核）

- Together AI：无免费试用，首充至少 $15，旧 $25 赠送已消失。
- fal.ai：无标准注册赠额，API 预付；Sandbox 偶发额度不能用于 API。
- DeepInfra：无赠额，须绑卡或预付。
- getimg.ai：官网明说无免费计划，API 最低充值 $10。
- Segmind：无永久免费额度，$10 起充（个别源称预置 $1，太小且冲突）。
- xAI/Grok API：现行无免费档，旧 beta 赠额已过期。
- Hyperbolic：推理 API 已取消生图。
- AI/ML API：官网 FAQ 称 Free Tier 已暂停，至少 $20 充值。
- Eden AI：只有 Sandbox 模拟 token。
- Chunkify：$10 赠额属实但是视频转码，非生图。
- StepFun 阶跃：生图 API 已于 2026-10-10 下线退役。
- MiniMax：生图按量付费，未查到注册赠额。讯飞星火：免费额度为文本 token，生图免费 API 数字未查到。

## 接入建议顺序

1. SenseNova：手机号注册拿 Key 即可，量级碾压（1,500 次/5h、4K、无水印公测期）；注意公测政策可变、URL 24h 转存、成人严。
2. GrexLabs：零注册直接接进池子当免注册档，auto 链容错；512px 实际尺寸与上游重叠要写进 provider 备注。
3. VModel：邮箱注册领 $10，先核普通文生图模型单价与赠额到账再批量。
4. Magic Hour / NavyAI：注册后先实测到账 credits 与单张扣费，再定级；NavyAI 须 Discord 账号，Key 生成时效说法冲突（有人称等 7 天、有人称注册即有）。
5. deAPI：仅当愿意验卡时启用，$5≈1,361 张性价比高但卡门槛与主人虚拟卡情况需先确认能过验。
