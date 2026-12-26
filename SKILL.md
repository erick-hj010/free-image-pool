---
name: free-image-pool
description: 免费聚合生图技能。一个出口调度多家免费生图源：普通档免注册开箱可用；成人档走 Hugging Face 公开模型演示接口，填免费 HF token 后约 8 张/天。含各源免费额度与注册拿 Key 清单，Key 接进同一出口加量。成人内容仅限虚构成年角色。
---

# 免费聚合生图技能（一个出口，两档）

定位：给智能体用的免费聚合生图工具。免注册源开箱可用，注册源按清单拿 Key 接进同一个出口，失败自动换源。

合规前提（先读）：
- 成人档只生成虚构成年角色，不生成真人、名人或任何未成年形象。
- **成人档出图必须加强虚构成人：提示词开头明确写 `fictional adult character` 并给出明确成年年龄（如 `30-year-old`），人物外貌与气质须明确成年，不得使用任何可能被理解为未成年或真人的描述。**
- 使用用户本人的账号与邮箱注册；年龄确认、验证码、人机验证由用户本人完成，智能体不代勾年龄声明。
- 遵守各源头站点的服务条款与用户所在地法律；免费额度以官网当日口径为准。
- API Key 只存本地 `config.json` 或环境变量，不发聊天、不提交仓库。

## 形态

- **一个出口**：本地 OpenAI 兼容接口，或一条命令，同一套调度。
- **普通档** `free-normal`：免注册为主（GrexLabs、Pollinations、OVHcloud、AI Horde），注册量大为辅（Cloudflare 每天约 170 张、Runware 注册送 $2、硅基流动、智谱、Hugging Face）。GrexLabs 在普通档调度中先尝试，免注册源受上游额度和服务状态影响。
- **成人档** `free-adult`：主力是 Hugging Face 上公开的成人向模型演示（Spaces）脚本直连，填免费 HF token 后约 8 张/天/号（一个月实测），匿名额度小；Perchance 网页版可由用户自己填词使用；AI Horde 成人通道排队兜底，返回图必须亲眼验图确认尺度，文件存在不等于达标。
- 调度自动：有 Key 的快源优先，免注册源顺序回退，限流/失败自动换源，用户不用选源头。

## 做法

1. 确认 Python 3，把 `free_image.py` 放到工作目录。先跑 `python3 free_image.py --status` 看哪几家可用、缺哪把 Key；注册填 Key 后跑 `python3 free_image.py --check` 逐家验收真出图。
2. 出图（提示词英文更稳，中文先译英文；成人档提示词写清 fictional adult 与明确成年年龄）：

   ```bash
   python3 free_image.py "<英文描述>" -o output.jpg            # 普通档
   python3 free_image.py "<英文描述>" --tier adult -o out.webp # 成人档
   python3 free_image.py "<英文描述>" --count 4 -o outs.jpg    # 批量
   ```

   或起出口给别的程序接：`python3 free_image.py --serve 8787`，然后 POST `http://127.0.0.1:8787/v1/images/generations`，`{"model":"free-normal","prompt":"..."}`（成人档 model 换 `free-adult`），返回 `data[0].b64_json`。
3. 验收：打印「成了: 文件（N 字节，档位，来自 源头）」才算成功，亲眼看图后把图发给用户。失败如实说，不要编造已出图。

## 按注册难度排序（从易到难，照顺序弄）

**第 0 档 免注册，装上直接用**：GrexLabs、Pollinations、OVHcloud、AI Horde（普通+成人）、Perchance（网页，用户自用）、Raphael、Craiyon、Fotor、Hotpot、BFL Playground。

**第 1 档 邮箱注册免绑卡，拿 Key 接出口（优先弄这档）**：Cloudflare Workers AI（每天约 170 张，最值）、Hugging Face（成人档主力，约 8 张/天/号）、Agnes AI（免费）、LightCanvas（每天 10 张）、NovAI（免费模型每天 10 次）、imageapi.org（每天 50 次）、Runware（送 $2 约 1000 张）、WaveSpeed（送 $1）、Stability（送 25 credits）、Yir（送 $0.30）、Replicate（少量）。

**第 2 档 邮箱注册网页额度（接不了 API，引导用户网页用）**：Krea（每天约 50 张）、Recraft（30 张）、Magnific（20 张）、Tensor.art（50 积分，禁成人）、SeaArt（约 21 张，禁成人）、Leonardo（150 token）、NightCafe、Ideogram、Playground、OpenArt、Prodia；成人网页源 PixAI（约 12 张/天）、Kyrune、Promptchan、Mage、Civitai、Venice、SoulGen、Nectar、SugarLab。Google/微软/Adobe 账号类：Flow/Nano Banana、ChatGPT、Gemini、Bing、Firefly，有账号直接用。

**第 3 档 手机号/实名（量大但门槛高，按需）**：硅基流动 Kolors（手机号，标免费）、智谱 CogView（大陆手机号+实名，免费模型）、NVIDIA NIM（手机号）、魔搭（阿里云实名，每天 250 魔粒）、火山 Seedream（实名送 450 张）、阿里百炼万相（实名送约 200 张，注意用完自动转付费先开「用完即停」）、腾讯混元（实名各 50 次/年）；网页即梦、通义万相、LiblibAI、豆包、文心一格。

弄的顺序：先 0 档开箱，再 1 档邮箱接 Key 加量，2 档网页补产量，3 档最后。全部 91 家明细在 providers.json。

## 注册清单（按需注册，拿 Key 接出口）

缺哪把 Key 就注册哪家，Key 写进同目录 `config.json`（格式 `{"CF_API_TOKEN": "..."}`）或环境变量。

| 源头 | 免费额度 | 注册 | Key 在哪拿 | 填哪个变量 |
|---|---|---|---|---|
| Cloudflare Workers AI | 每天约 170 张 FLUX | dash.cloudflare.com/sign-up 邮箱注册，免绑卡 | 控制台 Workers AI 建 API Token，账号 ID 在控制台右侧 | `CF_ACCOUNT_ID`、`CF_API_TOKEN` |
| Hugging Face | 成人档约 8 张/天/号 | huggingface.co/join 邮箱注册 | Settings > Access Tokens | `HF_TOKEN` |
| 硅基流动 Kolors | Kolors 标免费 | cloud.siliconflow.cn 手机号注册 | 控制台 API 密钥新建 | `SILICONFLOW_API_KEY` |
| 智谱 CogView-3-Flash | 免费模型 | open.bigmodel.cn，大陆手机号+实名 | 控制台 API Keys 新建 | `ZHIPU_API_KEY` |
| Runware | 注册送 $2 约 1000 张 | runware.ai 注册 | 控制台 API Keys | `RUNWARE_API_KEY` |
| Agnes AI | Image Flash 促销 $0 | agnes-ai.com 注册 | 控制台 API Keys | `AGNES_API_KEY` |
| AI Horde（可选） | 匿名也能用，注册排队优先 | aihorde.net/register | 注册后页面给 Key | `AIHORDE_API_KEY` |

## 注册接入流（智能体协助，用户过验证）

用户说「加量/注册」时，智能体照此协助，不要把整套步骤甩给用户：
1. 从注册清单挑一家（成人档先 Hugging Face；普通档优先 Cloudflare 每天约 170 张，其次 Runware、Agnes）。
2. 用浏览器打开注册页，用用户邮箱填表；验证码、人机验证、年龄确认交用户本人完成。需要绑卡的跳过换下一家并告知。
3. 注册后进控制台按清单位置建 API Key，填进同目录 config.json 对应变量（模板 config.example.json）。
4. 跑 `python3 free_image.py --check` 验收该家真出图，通过才报用户「接好了」；失败按报错排查（Key 填错/额度未开通/模型名变化），排查不了换下一家并如实说。
5. 一家接好再问用户要不要继续加，不一次注册一堆。

## 成人档选用顺序（照此执行）

**第一：HF 公开模型演示脚本直连。** 代码已接 Pickullz 与 Searing 两台，`--tier adult` 自动轮换：先注册免费 HF 账号拿 token 填进 config 的 HF_TOKEN，约 8 张/天/号（一个月实测）；匿名额度小，单张约 10–60 秒。不用浏览器。额度用完报错 ZeroGPU limit，自动换下一源。传输走 curl（提交、拉流、下载都是），urllib 经部分代理会被掐断，代码已处理。

**第二：Perchance 网页，用户自用。** HF 额度用完时，用户自己打开 perchance.org/ai-text-to-image-generator 填词最稳：Art Style 选 Professional Photo、Shape 选 Portrait、填英文提示词（虚构成年人物写清年龄与 fictional）、点 generate，数十秒出 512x768 无水印图，下载走图下 private save → 底部 private gallery → download。如站点弹出年龄确认或内容设置，由用户本人按站点规则完成，智能体不代勾。智能体浏览器代操作成功率不保证，失败就改走第一或第三条，不要反复重试同一路径。

**第三：AI Horde 接口排队兜底。** 前两条都不可用时自动入队，慢，可能几十分钟；2026-12-26 两次实测默认模型返回穿衣服的图，不算成人档成功，必须验图。

## 限制（提前告诉用户）

- 免注册源是慢车道：Pollinations 每 45 秒一张带标志、共享出口可能限流；AI Horde 匿名排队可能几十分钟，成人档工人更少、更慢。
- 注册源额度以官网当日为准，免费政策常变；接 Key 后先小样实测再批量。
- 同提示词同种子出同一张，换图换 `--seed`。
- 成人档每天定量（约 8 张/号），适合定量出图，不适合批量；账号须为用户本人注册持有。

## 失败处理

- 失败先看报错类别：额度用完（ZeroGPU limit）等重置或换源；限流（429）等冷却或换源；Key 无效回注册清单核对变量名与值；排队超时换源。
- 同一路径连续失败两次就换源头或换形态，不要原样反复重试。
- 回报只带结论：成功报文件路径、字节数、来源；失败报卡在哪一类和下一步选项。如实汇报，不编造结果。
