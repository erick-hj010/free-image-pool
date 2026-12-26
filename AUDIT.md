# free-image-pool 代码审计

审计范围为本目录的 `free_image.py`、`providers.json`、`config.example.json`、`SKILL.md`、`README.md` 与两份 `enrich2-*.md`。没有读取目录外内容，没有读取或输出密钥，没有联网探活或实际生成图片。额度和远端服务当前状态无法通过本次离线审计重新确认。

## 已修复

| 位置 | 问题与影响 | 修复 |
|---|---|---|
| `free_image.py:44-68` | 配置读取使用系统默认编码并吞掉一切异常，损坏或格式错误的 `config.json` 会伪装成未配置；上游异常正文可能回显 API Key 并进入日志或服务响应。 | 明确以 UTF-8 读取，只容忍配置文件不存在；新增错误文本脱敏和长度限制，并用于调度、验收及服务错误响应。 |
| `free_image.py:74-98` | 冷却状态以非原子写入，多线程请求可能读到半截 JSON 或覆盖状态。 | 使用进程内锁、UTF-8 临时文件和 `os.replace` 原子替换，写失败时清理临时文件。 |
| `free_image.py:107-120` 及各源适配函数 | 多个适配器把任何响应字节当图片或根据声明的 Content-Type 猜扩展名。JSON 错误页或 HTML 可能被保存成图片。 | 对源返回内容统一检查 JPEG、PNG、WebP 文件签名，Base64 解码启用严格校验；扩展名由实际字节确定。HTTPS 下载拒绝非 HTTPS 地址。 |
| `free_image.py:282-381` | curl 配置通过拼接 HF Token 生成，Token 中的引号或反斜线可能改变 curl 配置；部分 curl 调用不检查 HTTP 错误，失败响应可能被当成事件流或图片。 | curl 改为参数数组传递请求头，避免配置语法注入；对调用启用失败状态检查并核对返回码，图片 URL 限制 HTTPS，URL 参数前加 `--` 防止被解析为选项。调用仍使用 `subprocess` 参数列表，没有 shell 字符串执行。 |
| `free_image.py:427-434` | 成人档文档要求明确虚构成年角色和年龄，但 CLI/API 原先没有执行该要求。 | 成人档现在要求提示词以 `fictional adult character` 开头，并包含至少 18 岁的 `N-year-old` 年龄表述。 |
| `free_image.py:537-560` | 服务端未限制请求体大小，缺少 prompt、无效 JSON 或非法尺寸会触发异常；异常响应可能暴露上游凭据。 | 请求体限制为 1 MiB，校验 JSON 对象、非空 prompt 和 64–2048 的尺寸；服务错误经过脱敏。 |
| `free_image.py` CLI 参数解析 | CLI 未限制批量数量和尺寸，错误值可能造成大量请求或被服务端拒绝。 | CLI 限制批量数量为 1–100、宽高为 64–2048。 |
| CLI 输出段 | 图片写入目标文件时若写入中断会留下半张文件。 | 写入目标目录中的临时文件，完整写入后原子替换目标文件。 |
| `README.md`、`SKILL.md` 的源头与命令说明 | README 称普通档有三家免注册源，漏掉代码中已接入的 GrexLabs；SKILL 未列 GrexLabs，调度优先级及默认参数也不完整。 | 两份文档补上 GrexLabs 与其调度位置；README 补充普通档默认值、扩展名行为及参数范围。91 条总清单数字与机器可读数据一致。 |

## 检查结果与未修项

- `providers.json` 是合法 JSON，`providers` 有 91 条，必需字段 `name`、`tier`、`status`、`quota` 齐全，名称无重复。`config.example.json` 是合法 JSON。
- `providers.json` 的状态值包含 `verified`、`verified-submit`、`verified-interface`、`implemented`、`web-only`、`planned`，均与文件内说明相容。没有发现明显损坏的 URL 字段格式。
- 实际运行代码接入 12 个调度条目，其中 AI Horde 跨两个档位；机器清单的 91 条包含网页源与待接源。这是清单总数和可调用代码数量不同的原因，现有文档已明确区分。
- OpenAI 兼容服务只监听 `127.0.0.1`，保留现有接口路径和模型名。CLI 命令、参数名与默认尺寸、计数、种子和输出名保持不变。输出扩展名按图片签名落盘，因此会以真实格式替换传入 `-o` 的扩展名。
- 没有删减源头。两份 `enrich2-*.md` 是研究记录，不是运行时源配置，本次未改其结论或额度内容。
- 没有执行 `--check`，因为它会真实调用已配置的生图源。免费额度、远端格式变更、真实 API Key 下是否可生成，以及图像是否符合用户想要的内容，均未在本次离线验证中确认。
- 图片签名校验覆盖代码支持的 JPEG、PNG 和 WebP。若未来上游返回其他真实图片格式，需要先显式扩展签名识别。

## 验证

- `python3 -m py_compile free_image.py`：通过。
- 对 `providers.json` 和 `config.example.json` 做 JSON 解析：通过。
- `providers.json` 91 条、字段完整、名称唯一：通过。
- `python3 free_image.py --help`：通过。
- `python3 free_image.py --status`：通过，未发现 Key，未发起网络请求。
- 离线图片签名检查：JPEG、PNG、WebP 识别通过，HTML 错误页拒收；成人档缺少规定前缀或年龄时拒收。
- 未运行生图、批量探活或联网检查。
