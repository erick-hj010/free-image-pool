# free-image-pool · Muse 免费聚合出图技能
![cover](cover.png)


**给 Muse 用的免费聚合出图技能：可免费生图，包含各网站免费额度注册接口。** 不用付费、不用绑卡：免注册源开箱可用；你注册过的网站，把 Key 填进来，免费额度自动汇进同一个出口。普通档、成人档分开，调度自动，谁快谁出、限流自动换源。

![示例](examples/cat-window.jpg)

## 装上就用（工具形态）

需要 Python 3，不用装任何包。下载本仓库，或只拿 `free_image.py` 一个文件。

```bash
python3 free_image.py --status                                    # 看哪几家可用、缺哪把Key
python3 free_image.py "an orange tabby cat by a window" -o cat.jpg  # 普通档出图
python3 free_image.py "a cat" --tier adult -o cat.webp              # 成人档出图
python3 free_image.py "a cat" --count 4 -o cats.jpg                 # 批量
```

提示词英文更稳。打印「成了」并写明来自哪个源头，才算出图成功。

未指定时使用普通档、768×768、单张、seed 42，输出名为 `output.jpg`。实际文件扩展名按返回图片格式确定。批量数量支持 1–100，宽高支持 64–2048。

**免注册开箱体验**：普通档四源自动调度。GrexLabs 先尝试，Pollinations（约3秒，每45秒一张）与 OVHcloud SDXL（约11秒，每分钟2张）随后回退，AI Horde 排队兜底。源站限流、网络情况和额度会影响可用性，批量时可能等待冷却。成人档脚本直连 HF 成人向 Space（填免费 HF token 后约 8 张/天/号，一个月实测；匿名额度小）与 AI Horde 成人通道（排队慢，可能返回穿衣服的图，必须验图）；Perchance 站点成人实测通，但由用户在网页自用。成人档提示词必须以 `fictional adult character` 开头，并写明成年年龄，例如 `30-year-old`。

## 填 Key 加量（你注册的接进来）

免注册源是慢车道。产量靠你自己注册的免费额度：注册一家、填一把 Key，池子就多一家。Key 写同目录 `config.json`（如 `{"RUNWARE_API_KEY": "..."}`）或环境变量，不要提交到仓库。

| 源头 | 免费额度 | 注册 | Key 在哪拿 | 填哪个变量 |
|---|---|---|---|---|
| Cloudflare Workers AI | 每天约170张FLUX | dash.cloudflare.com 邮箱注册免绑卡 | 控制台 Workers AI 建 Token，账号ID在右侧 | `CF_ACCOUNT_ID`、`CF_API_TOKEN` |
| Runware | 注册送$2约1000张，一次性 | runware.ai | 控制台 API Keys 新建 | `RUNWARE_API_KEY` |
| 硅基流动 Kolors | Kolors标免费 | cloud.siliconflow.cn 手机号 | 控制台 API 密钥新建 | `SILICONFLOW_API_KEY` |
| 智谱 CogView-3-Flash | 免费模型 | open.bigmodel.cn 手机号+实名 | 控制台 API Keys 新建 | `ZHIPU_API_KEY` |
| Hugging Face FLUX | 小额免费额度 | huggingface.co/join 邮箱 | Settings > Access Tokens | `HF_TOKEN` |
| AI Horde（可选） | 匿名可用，注册排队优先 | aihorde.net/register | 注册后页面给 Key | `AIHORDE_API_KEY` |
| GrexLabs | 公开称匿名100次/天，政策可能变化 | 免注册 | 无需 Key | — |

## 接口形态（给程序/智能体接）

工具也能当本地接口用，OpenAI 兼容格式：

```bash
python3 free_image.py --serve 8787
curl http://127.0.0.1:8787/v1/images/generations \
  -H "Content-Type: application/json" \
  -d '{"model":"free-normal","prompt":"a cat"}'   # 成人档 model 换 free-adult
```

返回 `data[0].b64_json`，另带 `provider`（实际出图的源头）和 `tier`。`GET /v1/models`、`GET /providers` 看档位与各源就绪状态。给智能体的说明在 `SKILL.md`。

## 全部源头清单（providers.json 共 91 条，以下为节选），2026-12-26 核查，额度以官网当日为准）

普通档：免注册为主，注册量大为辅。

| 源头 | 注册 | 免费额度 | 状态 |
|---|---|---|---|
| Pollinations Classic | 不用 | 免注册，每IP每45秒一张，最大768x768，JPEG带标志 | ✅ 实测 |
| AI Horde | 不用 | 免注册匿名排队，最大576x576；成人档nsfw标记只派接受成人内容的志愿者机器；注册拿Key排队优先 | verified-submit |
| Perchance | 不用 | 网页免注册无水印；浏览器代操作实测一次4张512x768；接口有人机验证 | ✅ 实测(泳装档) |
| Cloudflare Workers AI | 注册 | 每天10,000 Neurons，FLUX.1 schnell约170张/天，UTC零点重置 | 已接代码 |
| Runware | 注册 | 企业邮箱注册送$2，一次性，约1000张FLUX schnell | 已接代码 |
| 硅基流动 SiliconFlow Kolors | 注册 | Kwai-Kolors/Kolors 价格页标免费；实名后另有代金券活动至2026-12-31 | 已接代码 |
| 智谱 CogView-3-Flash | 注册 | 免费生图模型，并发按账号等级；需大陆手机号+实名 | 已接代码 |
| Hugging Face | 注册 | 免费推理额度小额，FLUX.1 schnell | 已接代码 |
| WaveSpeed | 注册 | 新账号送$1，一次性，免绑卡 | 待接 |
| Stability AI | 注册 | 注册送25 credits约$0.25，一次性 | 待接 |
| Tensor.art | 注册 | 每天50积分；2026年起明文禁成人内容，网页使用 | 网页 |
| SeaArt | 注册 | 每天130 Stamina约21张；明文禁成人，网页使用 | 网页 |
| Leonardo | 注册 | 每天150 token，约15-30张；API为付费，免费额度在网页 | 网页 |
| NightCafe | 注册 | 每天5积分，网页使用 | 网页 |
| Ideogram | 注册 | 每周30积分，网页使用 | 网页 |
| OVHcloud SDXL | 不用 | 免注册免Key匿名每IP每分钟2张，2027-02-10退役 | 已接代码 |
| GrexLabs | 不用 | 匿名接口；一次实测返回512×512图像，额度口径以服务方为准 | 已接代码 |
| Agnes AI | 注册 | Image Flash促销$0，免费Key限速20次/分钟 | 已接代码 |
| NVIDIA NIM | 注册 | FLUX.1-schnell试用额度，约40次/分钟，仅测试用途，需手机号 | 待接 |
| 魔搭 ModelScope | 注册 | 每天250魔粒，绑阿里云实名，含通义万相/SD | 待接 |
| imageapi.org | 注册 | 每天50次免费请求免绑卡，FLUX/SDXL/Leonardo模型 | 待接 |
| Puter.js | 注册 | 用户自付模式，每用户每月免费额度未公布，GPT Image/Nano Banana/FLUX | 网页 |
| Replicate | 注册 | 少量免费运行Imagen/FLUX，次数未公布 | 待接 |
| Yir | 注册 | 注册送$0.30有效30天，GPT Image/Nano Banana/Seedream | 待接 |
| Krea | 注册 | 每天100算力单位，Krea2 Turbo约50张 | 网页 |
| Recraft | 注册 | 每天30积分约30张，公开图非商用 | 网页 |
| Magnific (原Freepik) | 注册 | 每天20张，个人用需署名 | 网页 |
| Playground | 注册 | 每3小时5张，每天下载2张 | 网页 |
| Bing Image Creator | 注册 | 每天15次快速+慢速至200次/24小时，微软账号 | 网页 |
| Google Flow / Nano Banana | 注册 | 每天至400张Nano Banana Lite，Pro约20张 | 网页 |
| ChatGPT 免费版 | 注册 | GPT Image每天约3张 | 网页 |
| Gemini 免费版 | 注册 | Nano Banana免费额度按账号 | 网页 |
| Adobe Firefly | 注册 | 免费版每日额度未公布 | 网页 |
| Raphael AI | 不用 | 免注册基础模型不限量 | 网页 |
| Civitai | 注册 | 每日免费Buzz，成人生成在civitai.red量小 | 网页 |
| Venice.ai | 注册 | 免费版每天15张过滤版，成人需Pro | 网页 |

成人档：注册一个免费 HF 号填 token，约 8 张/天成人图（一个月实测），多账号可增加每日量。成人内容只限虚构成年角色。

| 源头 | 注册 | 免费额度 | 状态 |
|---|---|---|---|
| AI Horde | 不用 | 免注册匿名排队，最大576x576；成人档nsfw标记只派接受成人内容的志愿者机器；注册拿Key排队优先 | verified-submit |
| Perchance | 不用 | 网页免注册无水印；浏览器代操作实测一次4张512x768；接口有人机验证 | ✅ 实测(泳装档) |
| PixAI | 注册 | 每天10,000积分约12张，成人需成年验证；以网页为主，接口待核 | 网页 |
| Kyrune | 注册 | 新号10积分，之后每天3积分约2-6张+20批量；生图无公开API，网页使用 | 网页 |
| Xavira | 注册 | 成人API注册送25积分约25张，一次性；需先建character_id，流程较重 | 待接 |
| Promptchan | 注册 | 每天免费Gems约10-30，约2-5张，带水印 | 网页 |
| Mage | 注册 | 注册送300 Gems一次性，160+模型含成人 | 网页 |
| Corny Studio | 注册 | 成人API新号送50积分 | 待接 |
| Wiro | 注册 | 无过滤多模型API，免费试用积分 | 待接 |
| Civitai | 注册 | 每日免费Buzz，成人生成在civitai.red量小 | 网页 |
| Venice.ai | 注册 | 免费版每天15张过滤版，成人需Pro | 网页 |
| SoulGen | 注册 | 每天约1-5积分，模糊水印，口径不一 | 网页 |
| Nectar AI | 注册 | 每天10张免费 | 网页 |

机器可读清单在 `providers.json`，每家标状态：实测 / 已接代码 / 网页 / 待接。网页源接不了接口的，智能体可用浏览器代操作。

## 说清短板

免注册源慢：Pollinations 按IP限流，AI Horde 匿名排队可能几十分钟，成人档工人更少更慢。注册源越多，每日可用量越大。免费政策常变，本仓库只报核查过的，状态标在 providers.json。

## 验证口径（严谨版）
- ✅ 实测：2026-12-26 真出图并亲眼看过（Pollinations、OVHcloud、硅基流动、Perchance 泳装档代操作）。
- verified-submit：只验过提交入队，未等到出图（AI Horde 普通/成人档）。
- 已接代码：已加入调度；Cloudflare、智谱、HF、Runware、Agnes 尚未在本地凭据下验收。GrexLabs 另有公开接口实测记录。
- 网页/待接：额度为 2026-12-26 检索核查，未实测，引用前复核官网。
成人尺度：Perchance 网页版由用户本人按站点规则完成年龄确认后使用，站点实测可出成人写实图；智能体浏览器代操作成功率不保证（2026-12-26 复测）。HF 脚本直连带 token 同日实测出成人图；AI Horde 默认模型两次返回穿衣服的图，不算成人档成功。成人内容只限虚构成年角色。

@airekeblz
