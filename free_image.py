#!/usr/bin/env python3
"""免费生图聚合 · 一个出口，两档分流。只用 Python 标准库。

形态:
    一个出口   本地 OpenAI 兼容接口（--serve），或一条命令（CLI），二选一同一套调度
    普通档     Pollinations / AI Horde（免注册）+ Cloudflare / 硅基流动 / 智谱 /
               Hugging Face（注册拿 Key 后自动进池，免费额度）
    成人档     HF 公开成人向模型演示脚本直连（填 HF_TOKEN 约8张/天/号）
               + AI Horde 成人通道排队兜底
    调度       有 Key 的快源优先；免注册源顺序回退；限流/失败自动换源；批量逐张

用法:
    python3 free_image.py "a cat" -o cat.jpg                 # 普通档
    python3 free_image.py "a cat" --tier adult -o cat.webp   # 成人档
    python3 free_image.py "a cat" --count 4 -o cats.jpg      # 批量聚合
    python3 free_image.py --serve 8787                       # 起一个出口服务
    python3 free_image.py --status                           # 各源头状态/缺哪把 Key

出口服务（OpenAI 兼容）:
    POST http://127.0.0.1:8787/v1/images/generations
    {"model": "free-normal", "prompt": "a cat"}   # 或 "free-adult"
    GET  http://127.0.0.1:8787/v1/models
    GET  http://127.0.0.1:8787/providers

Key 放环境变量或同目录 config.json（不要提交到仓库）:
    CF_ACCOUNT_ID / CF_API_TOKEN        Cloudflare Workers AI，每天约170张FLUX
    SILICONFLOW_API_KEY                 硅基流动 Kolors，价格页标免费
    ZHIPU_API_KEY                       智谱 CogView-3-Flash，免费模型
    HF_TOKEN                            Hugging Face 免费额度
    AIHORDE_API_KEY                     可选，注册后排队优先级高于匿名
注册清单见 providers.json 与 SKILL.md。
"""
import argparse, base64, json, os, re, shutil, subprocess, sys, tempfile, threading, time, uuid, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, ".state.json")
UA = "Mozilla/5.0 free-image-pool/1.0"
POLL_BASE = "https://image.pollinations.ai/prompt/"
HORDE = "https://aihorde.net/api/v2"
POLL_COOLDOWN = 45
STATE_LOCK = threading.Lock()

def config():
    cfg = {}
    try:
        with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict):
            raise ValueError("config.json 必须是 JSON 对象")
    except FileNotFoundError:
        pass
    for k in ["CF_ACCOUNT_ID", "CF_API_TOKEN", "SILICONFLOW_API_KEY",
              "ZHIPU_API_KEY", "HF_TOKEN", "AIHORDE_API_KEY",
              "RUNWARE_API_KEY", "AGNES_API_KEY"]:
        if os.environ.get(k):
            cfg[k] = os.environ[k]
    return cfg

def safe_error(exc):
    msg = str(exc)
    try:
        for value in config().values():
            if isinstance(value, str) and len(value) >= 4:
                msg = msg.replace(value, "[REDACTED]")
    except Exception:
        pass
    return msg[:500]

def log(msg):
    print(msg, file=sys.stderr)

# ---------- 冷却记账 ----------
def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
        return state if isinstance(state, dict) else {}
    except Exception:
        return {}

def poll_ready_in():
    return max(0, load_state().get("pollinations_next", 0) - time.time())

def mark_poll_used():
    with STATE_LOCK:
        st = load_state()
        st["pollinations_next"] = time.time() + POLL_COOLDOWN
        tmp = STATE + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(st, f)
            os.replace(tmp, STATE)
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass

def http_json(url, payload, headers, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={**headers, "Content-Type": "application/json",
                                          "User-Agent": UA}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r), r.headers.get_content_type()

def sniff_ext(data):
    if data[:3] == b"\xff\xd8\xff": return "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n": return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "webp"
    raise RuntimeError("上游返回的不是图片")

def write_image(path, data):
    """Write beside the destination and atomically replace it after a full write."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".free-image-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def download(url):
    if urllib.parse.urlsplit(url).scheme.lower() != "https":
        raise RuntimeError("拒绝非 HTTPS 图片下载")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

# ---------- 源头实现：每个返回 (bytes, ext) ----------
def src_pollinations(prompt, w, h, seed, tier):
    q = urllib.parse.urlencode({"width": w, "height": h, "seed": seed})
    url = POLL_BASE + urllib.parse.quote(prompt, safe="") + "?" + q
    data = download(url)
    mark_poll_used()
    if len(data) < 5000 or data[:3] != b"\xff\xd8\xff":
        raise ValueError("返回的不是正常 JPEG")
    return data, "jpg"

def _horde(path, payload=None, method=None):
    key = config().get("AIHORDE_API_KEY", "0000000000")
    headers = {"apikey": key, "Client-Agent": "free-image-pool:1.0:anonymous",
               "Content-Type": "application/json", "User-Agent": UA}
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(HORDE + path, data=data, headers=headers,
                                 method=method or ("POST" if payload is not None else "GET"))
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        return json.loads(body) if body else {}

def horde_submit(prompt, w, h, seed, tier):
    adult = tier == "adult"
    payload = {"prompt": prompt,
               "params": {"width": max(64, min(w, 576) // 64 * 64), "height": max(64, min(h, 576) // 64 * 64), "steps": 20,
                          "n": 1, "seed": str(seed)},
               "nsfw": adult, "censor_nsfw": not adult, "r2": True, "shared": False}
    last = None
    for attempt in range(3):
        try:
            return _horde("/generate/async", payload)["id"]
        except Exception as e:
            last = e
            log(f"[聚合] AI Horde 投递失败（{safe_error(e)}），重试 {attempt + 1}/3…")
            time.sleep(3)
    raise RuntimeError(f"AI Horde 投递三次失败: {last}")

def horde_poll(jid):
    st = _horde(f"/generate/check/{jid}")
    if st.get("faulted"):
        raise RuntimeError("AI Horde 任务失败")
    return bool(st.get("done")), st.get("wait_time"), st.get("queue_position")

def horde_fetch(jid):
    gens = (_horde(f"/generate/status/{jid}").get("generations") or [])
    if not gens:
        raise RuntimeError("AI Horde 返回为空，可能被过滤")
    img = gens[0]["img"]
    data = download(img) if img.startswith("http") else base64.b64decode(img, validate=True)
    return data, sniff_ext(data)

def horde_cancel(jid):
    try:
        _horde(f"/generate/status/{jid}", method="DELETE")
    except Exception:
        pass

def src_cloudflare(prompt, w, h, seed, tier):
    cfg = config()
    url = (f"https://api.cloudflare.com/client/v4/accounts/{cfg['CF_ACCOUNT_ID']}"
           f"/ai/run/@cf/black-forest-labs/flux-1-schnell")
    req = urllib.request.Request(url, data=json.dumps(
        {"prompt": prompt, "steps": 4, "seed": seed}).encode(),
        headers={"Authorization": f"Bearer {cfg['CF_API_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": UA}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        body, ctype = r.read(), r.headers.get_content_type()
    if ctype.startswith("image/"):
        return body, sniff_ext(body)
    d = json.loads(body)
    b64 = (d.get("result") or {}).get("image")
    if not b64:
        raise ValueError(f"Cloudflare 返回异常: {str(d)[:200]}")
    body = base64.b64decode(b64, validate=True)
    return body, sniff_ext(body)

def _openai_images(url, key, model, prompt, w, h, snap=None):
    if snap:
        w = h = snap
    d, _ = http_json(url, {"model": model, "prompt": prompt,
                           "image_size": f"{w}x{h}", "size": f"{w}x{h}", "n": 1},
                     {"Authorization": f"Bearer {key}"}, timeout=180)
    item = (d.get("data") or d.get("images") or [{}])[0]
    if item.get("b64_json"):
        body = base64.b64decode(item["b64_json"], validate=True)
        return body, sniff_ext(body)
    img_url = item.get("url")
    if not img_url:
        raise ValueError(f"返回无图片: {str(d)[:200]}")
    body = download(img_url)
    return body, sniff_ext(body)

def src_siliconflow(prompt, w, h, seed, tier):
    # Kolors 只认固定尺寸，768 会回 400（2026-12-26 实测），吸附到 1024x1024
    d, _ = http_json("https://api.siliconflow.cn/v1/images/generations",
                     {"model": "Kwai-Kolors/Kolors", "prompt": prompt,
                      "image_size": "1024x1024"},
                     {"Authorization": f"Bearer {config()['SILICONFLOW_API_KEY']}"},
                     timeout=180)
    url = (d.get("images") or [{}])[0].get("url")
    if not url:
        raise ValueError(f"硅基流动返回无图片: {str(d)[:200]}")
    body = download(url)
    return body, sniff_ext(body)

def src_zhipu(prompt, w, h, seed, tier):
    return _openai_images("https://open.bigmodel.cn/api/paas/v4/images/generations",
                          config()["ZHIPU_API_KEY"], "cogview-3-flash", prompt, w, h, snap=1024)

def src_huggingface(prompt, w, h, seed, tier):
    url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    req = urllib.request.Request(url, data=json.dumps({"inputs": prompt}).encode(),
        headers={"Authorization": f"Bearer {config()['HF_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": UA}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        body = r.read()
    return body, sniff_ext(body)


def src_runware(prompt, w, h, seed, tier):
    # Runware: 注册送$2约1000张FLUX schnell，一次性。POST数组任务，Bearer鉴权
    d, _ = http_json("https://api.runware.ai/v1",
        [{"taskType": "imageInference", "taskUUID": str(uuid.uuid4()),
          "model": "runware:101@1", "positivePrompt": prompt,
          "width": w, "height": h, "numberResults": 1,
          "deliveryMethod": "sync"}],
        {"Authorization": f"Bearer {config()['RUNWARE_API_KEY']}"}, timeout=180)
    item = (d.get("data") or [{}])[0]
    url = item.get("imageURL")
    if not url:
        raise ValueError(f"Runware返回无图片: {str(d)[:200]}")
    body = download(url)
    return body, sniff_ext(body)


def src_agnes(prompt, w, h, seed, tier):
    # Agnes Image Flash 当前促销$0，免费Key限速20RPM
    return _openai_images("https://apihub.agnes-ai.com/v1/images/generations",
                          config()["AGNES_API_KEY"], "agnes-image-2.5-flash", prompt, w, h, snap=1024)

def src_ovh(prompt, w, h, seed, tier):
    # OVHcloud SDXL 匿名免注册免Key，每IP每模型2次/分钟，2027-02-10退役
    # 实测: 不带鉴权头，size只认固定档
    size = "1024x1024" if w >= h else "1024x1536"
    d, _ = http_json("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/images/generations",
                     {"model": "stable-diffusion-xl-base-v10", "prompt": prompt,
                      "n": 1, "size": size}, {}, timeout=180)
    item = (d.get("data") or [{}])[0]
    if item.get("b64_json"):
        body = base64.b64decode(item["b64_json"], validate=True)
        return body, sniff_ext(body)
    if item.get("url"):
        body = download(item["url"])
        return body, sniff_ext(body)
    raise ValueError(f"OVH返回无图片: {str(d)[:200]}")

# 源头表: 名字, 档位, 需要的Key(空=免注册), 实现, 免费额度说明

def src_hf_searing(prompt, w, h, seed, tier):
    """HF 成人向 Space 脚本直连。填 HF_TOKEN 后约8张/天/号（一个月实测），匿名额度小。"""
    res = "Portrait · 832×1216" if h > w else "Square · 1024"
    data = [prompt, True, res, 8, 0.0, seed, False,
            "ugly, low quality, deformed, bad anatomy, blurry, mutated hands, clothes, clothing, censored"]
    return _gradio_space("s9coy-searing-krea2-nsfw.hf.space", "generate", data)


def src_grexlabs(prompt, w, h, seed, tier):
    """GrexLabs 免注册直连，匿名100次/天（2026-12-26实测）。"""
    body = json.dumps({"model": "auto", "prompt": prompt,
                       "size": f"{w}x{h}", "n": 1}).encode()
    req = urllib.request.Request("https://www.grexlabs.in/api/v1/images/generations",
        data=body, headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read())
    items = d.get("data") or d.get("images") or []
    item = items[0] if items else {}
    if item.get("b64_json"):
        data = base64.b64decode(item["b64_json"], validate=True)
        return data, sniff_ext(data)
    url = item.get("url")
    if not url:
        raise RuntimeError(f"GrexLabs 返回无图片: {str(d)[:200]}")
    data = download(url)
    return data, sniff_ext(data)

def _gradio_space(host, endpoint, data, timeout=900):
    headers = {"Content-Type": "application/json"}
    tok = config().get("HF_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    curl_path = shutil.which("curl")
    if curl_path:
        # POST 也走 curl：urllib 经代理会被掐断（2026-12-26 实测 Remote end closed）
        with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as tf:
            tf.write(json.dumps({"data": data}).encode())
            tf_path = tf.name
        try:
            proc = subprocess.run(
                [curl_path, "-fsS", "--max-time", "180", "-X", "POST",
                 "--header", "Content-Type: application/json"] +
                (["--header", "Authorization: Bearer " + tok] if tok else []) +
                ["--data-binary", "@" + tf_path,
                 f"https://{host}/gradio_api/call/{endpoint}"],
                capture_output=True, timeout=240)
        finally:
            os.unlink(tf_path)
        if proc.returncode != 0:
            raise RuntimeError("HF Space POST 失败: " + proc.stderr.decode("utf-8", "ignore")[:200])
        try:
            event_id = json.loads(proc.stdout)["event_id"]
        except (ValueError, KeyError, TypeError) as e:
            raise RuntimeError("HF Space 提交响应格式无效") from e
    else:
        req = urllib.request.Request(f"https://{host}/gradio_api/call/{endpoint}",
            data=json.dumps({"data": data}).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=180) as r:
            event_id = json.loads(r.read())["event_id"]
    url = f"https://{host}/gradio_api/call/{endpoint}/{event_id}"
    if curl_path:
        proc = subprocess.run(
            [curl_path, "-fsS", "-N", "--max-time", str(timeout)] +
            (["--header", "Authorization: Bearer " + tok] if tok else []) + [url],
            capture_output=True, timeout=timeout + 60)
        if proc.returncode != 0:
            raise RuntimeError("HF Space 事件流请求失败")
        lines = proc.stdout.decode("utf-8", "ignore").splitlines()
    else:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            lines = [ln.decode("utf-8", "ignore") for ln in r]
    event = ""
    payloads = []
    for line in lines:
        line = line.strip()
        if line.startswith("event:"):
            event = line[6:].strip()
            continue
        if not line.startswith("data:"):
            continue
        payloads.append((event, line))
    # 只取 complete 事件后的结果，避免拿到中间预览图；无 complete 时退回最后一条
    ordered = [ln for ev, ln in payloads if ev == "complete"] or [ln for _, ln in payloads][-1:]
    for line in ordered:
        try:
            payload = json.loads(line[5:])
        except Exception:
            continue
        if isinstance(payload, dict) and payload.get("error"):
            raise RuntimeError(f"HF Space: {payload['error']}")
        def find_url(x):
            if isinstance(x, dict):
                if x.get("url"):
                    return x["url"]
                for v in x.values():
                    u = find_url(v)
                    if u:
                        return u
            if isinstance(x, list):
                for v in x:
                    u = find_url(v)
                    if u:
                        return u
            return None
        img_url = find_url(payload)
        if img_url:
            if curl_path:
                if urllib.parse.urlsplit(img_url).scheme.lower() != "https":
                    raise RuntimeError("HF Space 返回了非 HTTPS 图片地址")
                proc = subprocess.run(
                    [curl_path, "-fsS", "--max-time", "180"] +
                    (["--header", "Authorization: Bearer " + tok] if tok else []) +
                    ["--", img_url],
                    capture_output=True, timeout=240)
                if proc.returncode != 0 or not proc.stdout:
                    raise RuntimeError("HF 图片下载失败")
                blob = proc.stdout
            else:
                req = urllib.request.Request(img_url, headers=headers)
                with urllib.request.urlopen(req, timeout=180) as img:
                    blob = img.read()
            return blob, sniff_ext(blob)
    raise RuntimeError("HF Space 未返回图片（额度用完或排队超时）")

def src_hf_pickullz(prompt, w, h, seed, tier):
    """Pickullz Krea2-Plus 成人向模型演示，成人档轮换台（接口2026-12-26核通）。"""
    return _gradio_space("pickullz-krea2-adult-nsfw-plus-zerogpu.hf.space", "generate",
        [prompt, "ugly, low quality, deformed, bad anatomy, blurry, mutated hands",
         "None", min(w, 1024), min(h, 1216), 8, 0.0, 1, seed, False, True])

PROVIDERS = [
    ("Cloudflare Workers AI", ["normal"], ["CF_ACCOUNT_ID", "CF_API_TOKEN"],
     src_cloudflare, "每天10,000 Neurons，约170张FLUX"),
    ("硅基流动 Kolors", ["normal"], ["SILICONFLOW_API_KEY"],
     src_siliconflow, "Kolors价格页标免费"),
    ("智谱 CogView-3-Flash", ["normal"], ["ZHIPU_API_KEY"],
     src_zhipu, "免费模型，并发按账号等级"),
    ("Hugging Face FLUX", ["normal"], ["HF_TOKEN"],
     src_huggingface, "免费额度，小额"),
    ("Runware", ["normal"], ["RUNWARE_API_KEY"],
     src_runware, "注册送$2约1000张FLUX schnell，一次性"),
    ("Agnes AI", ["normal"], ["AGNES_API_KEY"],
     src_agnes, "Image Flash促销$0，免费Key限速20次/分钟"),
    ("OVHcloud SDXL", ["normal"], [],
     src_ovh, "免注册免Key，每IP每分钟2张，2027-02-10退役"),
    ("GrexLabs", ["normal"], [], src_grexlabs,
     "免注册匿名100次/天，2026-12-26实测"),
    ("Pollinations", ["normal"], [], src_pollinations,
     "免注册，每IP每45秒一张，768x768带标志"),
    ("HF Pickullz Krea2-Plus", ["adult"], [],
     src_hf_pickullz, "成人向模型演示轮换台；填HF_TOKEN约8张/天/号（一个月实测），匿名额度小"),
    ("HF Searing Krea-2 NSFW", ["adult"], [],
     src_hf_searing, "脚本直连；填HF_TOKEN约8张/天/号（一个月实测），匿名额度小"),
    ("AI Horde", ["normal", "adult"], [], None,
     "免注册匿名排队，576x576；成人档走nsfw通道"),
]

def ready_providers(tier):
    cfg = config()
    out = []
    for name, tiers, keys, fn, note in PROVIDERS:
        if tier not in tiers:
            continue
        missing = [k for k in keys if not cfg.get(k)]
        out.append((name, fn, missing, note))
    return out

# ---------- 聚合调度 ----------
def generate(prompt, tier="normal", w=768, h=768, seed=42, timeout=3600):
    """返回 (bytes, ext, 源头名)。快源优先，免注册源顺序回退，失败自动换源。"""
    errors = []
    if tier == "adult":
        normalized = prompt.strip().lower()
        ages = [int(a) for a in re.findall(r"\b(\d{1,3})\s*(?:-|\s)?years?[\s-]old\b", normalized)]
        if (not normalized.startswith("fictional adult character") or not ages
                or any(a < 18 for a in ages)):
            raise ValueError("成人档提示词须以 fictional adult character 开头，并写明成年年龄（如 30-year-old），且不得出现未成年年龄")
    # 1) 有 Key 的快源逐个试
    for name, fn, missing, _ in ready_providers(tier):
        if fn is None or missing or name in ("Pollinations", "OVHcloud SDXL"):
            continue
        try:
            log(f"[聚合/{tier}] 试 {name}…")
            data, ext = fn(prompt, w, h, seed, tier)
            ext = sniff_ext(data)
            return data, ext, name
        except Exception as e:
            errors.append(f"{name}: {safe_error(e)}")
            log(f"[聚合/{tier}] {name} 没成（{safe_error(e)}），换源…")
    # 2) 免注册顺序回退: Pollinations(仅普通档) vs AI Horde
    if tier == "normal" and poll_ready_in() <= 0:
        try:
            log("[聚合/normal] Pollinations 可用，先用它…")
            data, ext = src_pollinations(prompt, w, h, seed, tier)
            ext = sniff_ext(data)
            return data, ext, "Pollinations"
        except Exception as e:
            mark_poll_used()
            errors.append(f"Pollinations: {safe_error(e)}")
            log(f"[聚合/normal] Pollinations 没成（{safe_error(e)}），投 AI Horde 并等冷却回抢…")
    if tier == "normal":
        try:
            log("[聚合/normal] 试 OVHcloud SDXL（免注册）…")
            data, ext = src_ovh(prompt, w, h, seed, tier)
            ext = sniff_ext(data)
            return data, ext, "OVHcloud SDXL"
        except Exception as e:
            errors.append(f"OVHcloud: {safe_error(e)}")
            log(f"[聚合/normal] OVHcloud 没成（{safe_error(e)}），投 AI Horde…")
    try:
        jid = horde_submit(prompt, min(w, 512), min(h, 512), seed, tier)
    except Exception as e:
        errors.append(f"AI Horde: {safe_error(e)}")
        raise SystemExit("源头都没出图：" + "；".join(errors))
    log(f"[聚合/{tier}] AI Horde 已入队（{jid}）" +
        ("，排队中…" if tier == "normal" else "，成人档排队中…"))
    deadline = time.time() + timeout
    while time.time() < deadline:
        if tier == "normal" and poll_ready_in() <= 0:
            try:
                data, ext = src_pollinations(prompt, w, h, seed, tier)
                ext = sniff_ext(data)
                horde_cancel(jid)
                return data, ext, "Pollinations（冷却后抢先）"
            except Exception as e:
                mark_poll_used()
                log(f"[聚合/normal] Pollinations 回抢没成（{safe_error(e)}）")
        try:
            done, wt, qp = horde_poll(jid)
        except Exception as e:
            done, wt, qp = False, None, None
            log(f"[聚合/{tier}] 查 AI Horde 失败（{safe_error(e)}）")
        if done:
            data, ext = horde_fetch(jid)
            ext = sniff_ext(data)
            return data, ext, "AI Horde" + ("（成人档）" if tier == "adult" else "")
        log(f"[聚合/{tier}] AI Horde 排队 {qp} 位、预计 {wt} 秒")
        time.sleep(min(15, max(1, poll_ready_in() if tier == "normal" else 15)))
    horde_cancel(jid)
    raise SystemExit("源头都没出图：" + "；".join(errors) + "；AI Horde 超时")

def generate_batch(prompt, count, tier="normal", w=768, h=768, seed=42):
    """批量：逐张生成逐张产出，单张失败不拖垮整批。产出 (序号, 结果或异常)。"""
    for i in range(count):
        try:
            yield i + 1, generate(prompt, tier, w, h, seed + i)
        except BaseException as e:
            yield i + 1, e

def show_status():
    cfg = config()
    print("免费生图聚合 · 一个出口两档")
    for tier, label in [("normal", "普通档"), ("adult", "成人档")]:
        print(f"[{label}]")
        for name, fn, missing, note in ready_providers(tier):
            state = ("可尝试（未验收）" if tier == "adult" else "可用") if not missing else f"缺Key: {', '.join(missing)}（注册清单见SKILL.md）"
            if name == "Pollinations" and poll_ready_in() > 0:
                state = f"冷却中，还剩 {poll_ready_in():.0f} 秒"
            print(f"  {name:<24} {state} · {note}")
    print("出口: python3 free_image.py --serve 8787 后 POST /v1/images/generations"
          "，model=free-normal / free-adult")

# ---------- 一个出口: OpenAI 兼容服务 ----------
class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/v1/models":
            self._json(200, {"data": [{"id": "free-normal", "object": "model"},
                                      {"id": "free-adult", "object": "model"}]})
        elif self.path == "/providers":
            cfg = config()
            self._json(200, {"providers": [
                {"name": n, "tiers": t, "ready": all(cfg.get(k) for k in keys),
                 "missing_keys": [k for k in keys if not cfg.get(k)], "quota": note}
                for n, t, keys, fn, note in PROVIDERS]})
        elif self.path == "/health":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/images/generations":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 1024 * 1024:
                return self._json(400, {"error": "请求体长度无效"})
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(req, dict) or not isinstance(req.get("prompt"), str) or not req["prompt"].strip():
                return self._json(400, {"error": "prompt 必须是非空字符串"})
            tier = "adult" if "adult" in str(req.get("model", "")) or req.get("tier") == "adult" else "normal"
            m = re.fullmatch(r"(\d+)(?:x(\d+))?", str(req.get("size", "768x768")).lower().strip())
            if not m:
                return self._json(400, {"error": "size 格式须为 宽x高，如 768x768"})
            w, h = int(m.group(1)), int(m.group(2) or m.group(1))
            if not (64 <= w <= 2048 and 64 <= h <= 2048):
                return self._json(400, {"error": "尺寸必须在 64 到 2048 之间"})
            try:
                seed = int(req.get("seed", 42))
            except (TypeError, ValueError):
                return self._json(400, {"error": "seed 必须是整数"})
            data, ext, src = generate(req["prompt"], tier, w, h, seed)
            self._json(200, {"created": int(time.time()), "provider": src, "tier": tier,
                             "data": [{"b64_json": base64.b64encode(data).decode()}]})
        except ValueError as e:
            self._json(400, {"error": safe_error(e)})
        except SystemExit as e:
            self._json(502, {"error": safe_error(e)})
        except Exception as e:
            self._json(500, {"error": safe_error(e)})

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="免费生图聚合：一个出口，两档分流")
    p.add_argument("prompt", nargs="?", help="画面描述，英文效果更稳")
    p.add_argument("-o", "--out", default="output.jpg")
    p.add_argument("--tier", choices=["normal", "adult"], default="normal",
                   help="normal=普通档 adult=成人档")
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--width", type=int, default=768)
    p.add_argument("--height", type=int, default=768)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--serve", type=int, metavar="PORT", help="起 OpenAI 兼容出口服务")
    p.add_argument("--status", action="store_true")
    p.add_argument("--check", action="store_true",
                   help="逐家实测已填Key的源头能否真出图（注册后验收用）")
    a = p.parse_args()
    if not 1 <= a.count <= 100:
        p.error("--count 必须在 1 到 100 之间")
    if not (64 <= a.width <= 2048 and 64 <= a.height <= 2048):
        p.error("--width 和 --height 必须在 64 到 2048 之间")
    if a.status:
        show_status(); sys.exit(0)
    if a.check:
        ok = bad = skip = 0
        for name, fn, missing, note in ready_providers("adult"):
            print(f"未验 {name}（成人档不做快速验收，避免无意生成成人图；--status 的可尝试仅指无需Key）"); skip += 1
        for name, fn, missing, note in ready_providers("normal"):
            if fn is None:
                print(f"跳过 {name}（排队源，不做快速验收）"); skip += 1; continue
            if missing:
                print(f"未接 {name}（缺 {', '.join(missing)}，注册清单见 SKILL.md）"); skip += 1; continue
            try:
                data, ext = fn("a red apple on a white table, photo", 768, 768, 42, "normal")
                print(f"通过 {name}（真出图 {len(data)} 字节）"); ok += 1
            except Exception as e:
                print(f"失败 {name}：{safe_error(e)}（查 Key 是否填对、额度是否开通）"); bad += 1
        print(f"验收结果：通过 {ok} 家，失败 {bad} 家，未接/跳过 {skip} 家")
        sys.exit(1 if bad else 0)
    if a.serve:
        print(f"出口已起: http://127.0.0.1:{a.serve}/v1/images/generations"
              f"（model=free-normal / free-adult）")
        ThreadingHTTPServer(("127.0.0.1", a.serve), Handler).serve_forever()
    if not a.prompt:
        p.error("需要画面描述，或用 --status / --serve")
    stem = os.path.splitext(a.out)[0] or a.out
    failed = 0
    for i, result in generate_batch(a.prompt, a.count, a.tier, a.width, a.height, a.seed):
        if isinstance(result, BaseException):
            failed += 1
            print(f"第 {i} 张失败: {safe_error(result)}", file=sys.stderr)
            continue
        data, ext, src = result
        ext = sniff_ext(data)
        path = f"{stem}-{i}.{ext}" if a.count > 1 else f"{stem}.{ext}"
        write_image(path, data)
        print(f"成了: {path}（{len(data)} 字节，{a.tier}档，来自 {src}）")
    if failed:
        print(f"批量完成：成功 {a.count - failed} 张，失败 {failed} 张", file=sys.stderr)
        sys.exit(1)
