# 破甲档深挖：HF Spaces 无审查生图（2026-12-26 核）

方法：HF API `api/spaces?search=nsfw/uncensored/Krea2/Qwen-Image uncensored/Z-Image/Flux uncensored/moss-image nsfw/Noct/porn/lustly`（各 limit=100，lastModified+likes 两排序，去重 1247 个）+ web 搜索；对 51 个候选逐个查 `api/spaces/<id>` runtime 与 `https://<host>/gradio_api/info`（无 token 直连）。**未真打任何图**，只核接口存活与参数。已有清单（Perchance…HF Krea2+Quiho 等）不重复。

## 额度口径（严谨版，先说清）

- 下表 verified-interface = 2026-12-26 无登录直连 `gradio_api/info` 成功拿到 named_endpoints，且 runtime=RUNNING。
- **生成额度未实测**：绝大多数是 ZeroGPU（zero-a10g），生成消耗访客自己的 ZeroGPU 日额度；HF 官方 agents.md 模板明示 ZeroGPU 匿名调用会失败、需 `X-HF-Authorization: Bearer $HF_TOKEN`。即：接口免登录可读 ≠ 免登录能出图，实际接入大概率要带 HF token（免费号额度/PRO 额度另算），匿名额度说法一律不采信。
- 唯一 cpu-basic 的是 ClickyGPT Z-Image，理论无 ZeroGPU 额度墙，但 CPU 跑 Z-Image-Turbo 是否真能出图存疑，未实打。

## 候选表（verified-interface，21 个）

| 名称 (space id) | hf.space 直链 | 模型/底模 | 接口参数摘要 | 额度 | 等级 |
|---|---|---|---|---|---|
| Pickullz/Krea2-Adult-NSFW-Plus-ZeroGPU（2026-12-23 新） | https://pickullz-krea2-adult-nsfw-plus-zerogpu.hf.space | Krea 2 Turbo (unsloth 镜像) + Quiho 去审查 LoRA（默认开）+ identity-edit LoRA | `/generate`: prompt, negative_prompt, style, width, height, steps, guidance_scale, num_results(1-4), seed, randomize_seed, use_nsfw → Results；另 `/edit` 图生图 | ZeroGPU 访客额度 | **verified-interface ★首选** |
| Favely/qwen-image-uncensored-omni-demo（2026-12-21） | https://favely-qwen-image-uncensored-omni-demo.hf.space | chatrlabs Qwen-Image-2.1-Uncensored-Omni 量化版，Turbo 8 步 LoRA | `/text_to_image`: prompt, negative_prompt, mode, resolution, seed → Result；另 `/edit_image` | ZeroGPU | **verified-interface ★** |
| Kenzie/moss-image-nsfw-uncensored-lora-demo（2026-12-25 最新） | https://kenzie-moss-image-nsfw-uncensored-lora-demo.hf.space | MOSS-Image-SFT + axiomofmind NSFW LoRA（触发词 moss_xvstyle 自动加） | `/generate`: prompt, negative_prompt, width, height, steps, guidance_scale, lora_scale, add_trigger, seed, randomize_seed | ZeroGPU | **verified-interface ★** |
| AAVV26/Krea2-Adult-NSFW-good（2026-12-14） | https://aavv26-krea2-adult-nsfw-good.hf.space | Krea2 uncensored（README 自述） | `/generate`: prompt, negative_prompt, width, height, steps, guidance, seed, batch, use_lora, lora_repo, lora_scale | ZeroGPU | verified-interface |
| px804/qwen-image-21-uncensored-omni（2026-12-20） | https://px804-qwen-image-21-uncensored-omni.hf.space | Qwen-Image 2.1 Uncensored Omni，Turbo 8/Standard 35 步 | `/generate`: prompt, image, mode, negative_prompt, size, steps, true_cfg_scale, seed | ZeroGPU | verified-interface |
| Rfael154/moss-image-nsfw-uncensored-lora-demo（2026-12-20） | https://rfael154-moss-image-nsfw-uncensored-lora-demo.hf.space | MOSS-Image NSFW LoRA，支持图生图 | `/generate`: prompt, input_image, strength, negative_prompt, width, height, match_input_size, steps, guidance_scale, lora_scale, add_trigger, seed, randomize_seed | ZeroGPU | verified-interface |
| 3DSpaceMan/moss-image-nsfw-lora-demo（2026-12-14） | https://3dspaceman-moss-image-nsfw-lora-demo.hf.space | MOSS-Image NSFW LoRA | `/generate`: prompt, negative_prompt, width, height, steps, guidance_scale, lora_scale, seed, confirm_adult | ZeroGPU | verified-interface |
| Anthonyasi/flux-anime-uncensored（2026-12-17） | https://anthonyasi-flux-anime-uncensored.hf.space | FLUX.1-dev 动漫微调 anime_MAX + Uncensored-V2 LoRA | `/generate`: prompt, guidance_scale, steps, seed, lora_scale, width, height | ZeroGPU | verified-interface（动漫向） |
| imagejon/Noct-Q-Uncensored-Demo | https://imagejon-noct-q-uncensored-demo.hf.space | Noctaluna Noct-Q Uncensored Qwen-Image-2.1（INT8 反量化） | `/generate`: prompt, negative_prompt, steps, guidance, seed, randomize_seed, width, height | ZeroGPU | verified-interface |
| Jaydisdollar/noct-q-uncensored-qwen-image | https://jaydisdollar-noct-q-uncensored-qwen-image.hf.space | 同上 Noct Q | `/generate` 同上 8 参 | ZeroGPU | verified-interface（Noct 备份） |
| alexander00001/Krea2-Adult-NSFW（96 likes，Pickullz 的原版） | https://alexander00001-krea2-adult-nsfw.hf.space | Krea 2 Turbo 成人版 | `/_on_generate`、`/_on_generate_1`：param_0..7 无名参数，需对照 /config 映射 | ZeroGPU | verified-interface（参数无名，接入成本高） |
| verveh/Krea-2-Turbo_I2I_IP_NSFW（2026-12-08） | https://verveh-krea-2-turbo-i2i-ip-nsfw.hf.space | Krea 2 Turbo + PornMaster/MuseByStableYogi checkpoint + LoRA 目录（含去审查 LoRA） | `/_generate_wrapper`：param_0..41 无名 42 参 | ZeroGPU | verified-interface（功能最全但参数最脏） |
| Rebelpink/Krea-2-Turbo_v2（2026-12-23） | https://rebelpink-krea-2-turbo-v2.hf.space | Krea-2-Turbo_v2 系（verveh 同族） | `/_generate_wrapper`：46 个无名参数 | ZeroGPU | verified-interface（同上） |
| SeanO12138/Krea-2-Turbo_v2-improved（25 likes） | https://seano12138-krea-2-turbo-v2-improved.hf.space | Krea-2-Turbo_v2 + LoRA 目录 + SeedVR2 超分 | `/run`：50 个无名参数 | ZeroGPU | verified-interface（同上） |
| XNet-admin-1/Krea-NSFW（2026-12-17，26 likes） | https://xnet-admin-1-krea-nsfw.hf.space | Krea 2 Turbo Revamped（ComfyUI 无头） | `/generate`: 仅 payload 一个参数（JSON 打包，需扒前端格式） | ZeroGPU | verified-interface（payload 格式未扒） |
| Daankular/Krea2T-Revamped（2026-12-18） | https://daankular-krea2t-revamped.hf.space | Krea2 Turbo Revamped 同族 | `/generate`: payload 单参 | ZeroGPU | verified-interface（同上） |
| Ziadhero/Krea2Max（2026-12-22） | https://ziadhero-krea2max.hf.space | Krea2（成人向未明示，名字沾边） | `/generate_image`: prompt, width, height, seed, steps, cfg | ZeroGPU | verified-interface（无审查未证实） |
| MarkTheArtist/Spicy-krea2 | https://marktheartist-spicy-krea2.hf.space | Krea2 + LoRA（trigger word 自动加） | `/generate_image`: prompt, width, height, seed, steps, cfg, sampler_name, enable_lora, lora_name, lora_strength, trigger_word, prompt_enhance…；另 `/generate_batch` | ZeroGPU | verified-interface |
| jt65/Qwen-Image-Edit-2511-LoRA-nsfw（34 likes） | https://jt65-qwen-image-edit-2511-lora-nsfw.hf.space | Qwen-Image-Edit-2511 + NSFW LoRA（编辑向） | `/infer`: gallery_images, prompt, lora_id, seed, randomize_seed, true_guidance_scale, num_inference_steps, width, height, auto_size | ZeroGPU | verified-interface（图生图/编辑） |
| IbarakiDouji/WAI-NSFW-illustrious-SDXL（283 likes） | https://ibarakidouji-wai-nsfw-illustrious-sdxl.hf.space | Illustrious SDXL WAI-NSFW（二次元） | `/generate`: prompt, negative_prompt, seed, custom_width/height, guidance_scale, num_inference_steps, sampler, model_name, aspect_ratio_selector, use_upscaler… | ZeroGPU | verified-interface（二次元档） |
| ClickyGPT/NSFW_Z-Image-Turbo（87 likes） | https://clickygpt-nsfw-z-image-turbo.hf.space | Z-Image-Turbo NSFW | `/infer`: prompt, negative_prompt, seed, randomize_seed, width, height, guidance_scale, num_inference_steps | **cpu-basic**（无 ZeroGPU 墙，速度存疑） | verified-interface（唯一 CPU） |

## web-only / planned（检索到但接口未核通，不算数）

- Poij3012/qwen-image-21-uncensored（213 likes，RUNNING zero-a10g）——`gradio_api/info` 404，疑旧版 Gradio 或关 API，需另探 `/info`/`/config`。
- LvHung1/moss-image-nsfw-uncensored-demo、properfool/nsfwadult（87 likes）——RUNNING 但 info 读取中断/连接被关，重试或可通。
- BoobyBoobs/Flux_Lustly_AI_Uncensored_NSFW_V1（272 likes，cpu-basic）、Heartsync/FREE-NSFW-HUB（768 likes，cpu-basic）——RUNNING 但 info 404（老 Gradio），网页端或可用，API 直连未证。
- eroqai/uncensored-image-generator（cpu-basic RUNNING）——info 通但 named_endpoints 为空（未命名端点），需 fn_index 调用。
- kkjjbhjv/krea2-turbo-uncensored-v1.1（2026-12-23）——Static 预览，作者明说 ZeroGPU 资格未批，planned。
- Cup7/Krea-2-Turbo-T2I-UC、ishara0629/qwen-image-21-uncensored-omni-duplicated、12labs/NSFW_Z-Image-Turbo——SLEEPING，唤醒后或可核。

## 剔除及理由

- RUNTIME_ERROR：Dee41282/qwen-image-uncensored-omni-demo（同族用 Favely 版）、Hahha8161/Krea-2-NSFW-V5-Demo、Simplefan/Flux-Lustly-Demo、stevegu1984/enhanceaiteam-Flux-Uncensored-V2、taxXXXkkk/NSFW-Uncensored-image、freevpn/Flux-Uncensored-AIOA、Deadmon/Z-Image-Turbo-NSFW、user9874/Flux_Lustly_AI_Uncensored_NSFW_V2。
- PAUSED：luctia1981、Heartsync/NSFW-Uncensored-image、OrbitOpus/Qwen-Image-Edit-NSFW、fishpasters/uncensored-imageTOimage2Ref（254 likes）、Simzy/nsfw-all-in-one、jkserge/Z_image_NSFW、Nillkiggers69/flux-uncensored-v2-demo。
- Static（无生成后端）：Arif1110/moss-image-nsfw-lora、Jesse311/nsfw_gen、Arial311/NSFW-Image-Generator、yadavsatya072 及大批 2026-12-14 前后批量复制的 uncensored-models-demo-* / moss static 副本。
- 名不副实：a54684685/sumanonline-qwen-image-2.1-uncensored 实为视频生成（/generate_video）；各类 NSFW 分类器/检测器/故事生成器已在初筛剔除。
- Z-Image 方向整体弱：搜到 20+ 个 NSFW_Z-Image-Turbo 副本，核的 4 个里仅 ClickyGPT（CPU）活着，其余 PAUSED/SLEEPING/RUNTIME_ERROR。

## 前三推荐

1. **Pickullz/Krea2-Adult-NSFW-Plus-ZeroGPU**——2026-12-23 新空间，参数全命名、use_nsfw 开关、一次 1–4 张、带图生图编辑，接入成本最低。
2. **Favely/qwen-image-uncensored-omni-demo**——Qwen-Image-2.1 去审查 Omni，`/text_to_image` 只有 5 个参数，Turbo 8 步省额度；Dee41282 同族已 RUNTIME_ERROR，用这台。
3. **Kenzie/moss-image-nsfw-uncensored-lora-demo**——2026-12-25 最新，MOSS-Image 新底模线，参数干净；与 Krea/Qwen 三条线互为备份。次选 AAVV26（Krea2，batch+自定义 LoRA repo）与 Noct Q 双台。
