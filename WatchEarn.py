#!/usr/bin/env python3
import hashlib
import io
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from http.cookiejar import MozillaCookieJar
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_PATH = os.path.join(BASE_DIR, "cookiewatchearn.txt")

HOST = "https://watchearn.vip"
AV_BASE = "https://aviso.bz/api/v1"
UA = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36"
WIN_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
PLAT = "Linux armv8l"

CFG = {
    "provider": "skibidixxx",
    "apikey": "f7457613bf1330fe8086b923de6dbccd",
    "email": "zalmanhavic@gmail.com",
    "password": "1januari2013",
    "in_url": "https://api.waryono.my.id/in.php",
    "res_url": "https://api.waryono.my.id/res.php",
}

MYT_APP_ID = "app_5b858fabb8f87a48b6c9cea0"
MYT_USER_ID = "we10875u"

YT_COOKIE = (
    "APISID=u4avEwmtGnAOZUWn/AI3SLI0L0DARdzPXk; "
    "CONSISTENCY=AO2o5cHfT5a8yOOZoCp0vzBrJ6KRFPa7VYRHvsza02EhxQOUIJpFbgpLfxoOWF0u4ZmSezP5JioW-1j5YdosW6RTrifnwPfio4pka09rfIW5X70HDMhnb6D9K4E; "
    "HSID=AFipwF9Vo3FtxU4l2; "
    "LOGIN_INFO=AFmmF2swRQIgCAMaZ1Gw4edeYsi4XwKcePb83paLSu1zoUanJsyFHpcCIQCc__g25CNtdMR081JNHW3kPR_RFx8fyhDkSgbMgy-Wjw:QUQ3MjNmeTVmendFTFN6MENXOGVBc3MyRGwwb0RIbE9xaWF4LXdjaHMwOHFuNUx3S0g1cWNwNmNZQ1laT2pyVVVlWjhLUjN0cWdOa3QyejQ0OV9nZW0tc2lGdW53SHoyQUllN2tNS3BMUUk5WXR5czNCYXRaV2h2UUpjcDd1bm9XcGFZQkg1dUtSc0tUVGZIYThiRGxfWDhMNFIxNlNUb1lB; "
    "PREF=tz=Asia.Jakarta&f7=100&f5=20000&f6=40000000&gl=ID; "
    "SAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; "
    "SID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfkxpYhgmhYKWn1IPGU84PkwACgYKARkSARUSFQHGX2MigG_AzGzEAGbVffune3aHQBoVAUF8yKqOifTriEqux4SZkI3AQGXE0076; "
    "SSID=Am-pdRSLKPTwzQhsJ; "
    "__Secure-1PAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; "
    "__Secure-1PSID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfNFIWyTIb8HRoIcolFt43uwACgYKARoSARUSFQHGX2MiCHOOPObhTTYbhYq8W_ucPxoVAUF8yKpoHTYvYuhYLHMD3-xrnbJJ0076; "
    "__Secure-3PAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; "
    "__Secure-3PSID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfDKcjgstIxLjmauvfNma-lwACgYKAYASARUSFQHGX2MiN1aOfgxCN439tdYwMUWPARoVAUF8yKrEWYiV3hKq4-I53ATNEVgY0076"
)

cj = MozillaCookieJar(COOKIE_PATH)
if os.path.exists(COOKIE_PATH):
    try:
        cj.load(ignore_discard=True, ignore_expires=True)
    except Exception:
        pass
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def log(msg, tag="i"):
    ts = time.strftime("%H:%M:%S")
    ic = {"i": "•", "ok": "✓", "wr": "⚠", "er": "✗"}.get(tag, "•")
    print(f"\r\033[2K[{ts}] {ic} {msg}", flush=True)


def wait_spin(label, secs):
    secs = max(0, int(secs))
    end = time.time() + secs
    while True:
        left = int(end - time.time() + 0.99)
        if left <= 0:
            break
        mm, ss = divmod(left, 60)
        print(f"\r\033[2K  ⏳ {label} {mm:02d}:{ss:02d}", end="", flush=True)
        time.sleep(1)
    print("\r\033[2K", end="", flush=True)


def http_req(url, data=None, headers=None, json_body=None, use_jar=True, timeout=30):
    h = {"User-Agent": UA, "Accept": "application/json, text/html;q=0.9,*/*;q=0.8"}
    if headers:
        h.update(headers)
    body = None
    if json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        h["Content-Type"] = "application/json"
    elif isinstance(data, dict):
        body = urllib.parse.urlencode(data).encode("utf-8")
        h["Content-Type"] = "application/x-www-form-urlencoded"
    elif isinstance(data, bytes):
        body = data

    req = urllib.request.Request(url, data=body, headers=h)
    try:
        fn = opener.open if use_jar else urllib.request.urlopen
        with fn(req, timeout=timeout) as resp:
            if use_jar:
                cj.save(ignore_discard=True, ignore_expires=True)
            return resp.status, resp.geturl(), resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", errors="ignore")
    except Exception as e:
        return 0, url, str(e)


def _parse_solver(raw):
    raw = raw.strip()
    try:
        j = json.loads(raw)
        return j.get("status") == 1, str(j.get("request", ""))
    except Exception:
        pass
    if raw.upper().startswith("OK|") and len(raw) > 3:
        return True, raw[3:].strip()
    return False, raw


def solve_turnstile(sitekey, action):
    log("Solving Turnstile...", "i")
    _, _, raw = http_req(
        CFG["in_url"],
        json_body={
            "apikey": CFG["apikey"],
            "methods": "turnstile",
            "domain": HOST,
            "sitekey": sitekey,
            "action": action,
            "json": 1,
        },
        use_jar=False,
    )
    ok, tid = _parse_solver(raw)
    if not ok or not tid:
        return None

    for _ in range(36):
        time.sleep(5)
        rq = urllib.parse.urlencode({"apikey": CFG["apikey"], "action": "get", "id": tid, "json": 1})
        _, _, rraw = http_req(f"{CFG['res_url']}?{rq}", use_jar=False)
        rok, val = _parse_solver(rraw)
        if rok and val:
            return val
        if "CAPCHA_NOT_READY" not in val:
            return None
    return None


def ensure_login():
    code, final_url, html = http_req(f"{HOST}/home/")
    if code == 200 and "/signin" not in final_url and "data-balance" in html:
        return True

    log("Login WatchEarn...", "i")
    _, _, shtml = http_req(f"{HOST}/signin")
    m_tok = re.search(r'name="_token"\s+value="([^"]+)"', shtml)
    m_key = re.search(r'data-auth-turnstile="([^"]+)"\s+data-scope="([^"]+)"', shtml)
    if not m_tok or not m_key:
        log("Token/sitekey login tidak ketemu", "er")
        return False

    tok, sitekey, scope = m_tok.group(1), m_key.group(1), m_key.group(2)
    cf_tok = solve_turnstile(sitekey, scope)
    if not cf_tok:
        log("Captcha login gagal", "wr")
        return False

    cb_code, _, cb_resp = http_req(
        f"{HOST}/captcha/check",
        data={"scope": scope, "token": cf_tok},
        headers={"X-CSRF-TOKEN": tok, "X-Requested-With": "XMLHttpRequest", "Referer": f"{HOST}/signin"},
    )
    try:
        if cb_code != 200 or not json.loads(cb_resp).get("ok"):
            log("Captcha ditolak", "wr")
            return False
    except Exception:
        log("Captcha gagal", "wr")
        return False

    code, _, resp = http_req(
        f"{HOST}/account/signin",
        data={"_token": tok, "email": CFG["email"], "password": CFG["password"]},
        headers={"Referer": f"{HOST}/signin", "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"},
    )
    try:
        if code == 200 and "redirect" in json.loads(resp):
            log("Login berhasil", "ok")
            return True
    except Exception:
        pass
    log("Login gagal", "er")
    return False


def get_balance():
    _, _, html = http_req(f"{HOST}/home/")
    m = re.search(r'data-balance[^>]*>\$?([0-9.]+)', html)
    if m:
        return float(m.group(1))
    return None


def yt_sapisid():
    m = re.search(r'(?:^|;\s*)(?:SAPISID|__Secure-3PAPISID|__Secure-1PAPISID)=([^;]+)', YT_COOKIE)
    return m.group(1).strip() if m else ""


def yt_innertube(endpoint, payload):
    sap = yt_sapisid()
    if not sap:
        return False, "SAPISID tidak ditemukan"
    ts = int(time.time())
    origin = "https://www.youtube.com"
    h = hashlib.sha1(f"{ts} {sap} {origin}".encode()).hexdigest()
    body = {
        "context": {"client": {"clientName": "WEB", "clientVersion": "2.20250101.00.00", "hl": "id", "gl": "ID"}},
        **payload,
    }
    code, _, raw = http_req(
        f"{origin}/youtubei/v1/{endpoint}",
        json_body=body,
        use_jar=False,
        headers={
            "Cookie": YT_COOKIE,
            "Authorization": f"SAPISIDHASH {ts}_{h}",
            "Origin": origin,
            "Referer": f"{origin}/",
            "X-Origin": origin,
            "User-Agent": WIN_UA,
        },
    )
    try:
        j = json.loads(raw)
        if 200 <= code < 300 and "error" not in j:
            return True, "ok"
        return False, j.get("error", {}).get("message", f"HTTP {code}")
    except Exception:
        return False, f"HTTP {code}"


def resolve_channel_id(task):
    for k in ("channel_id", "channelId", "ytId"):
        v = str(task.get(k) or "")
        if re.match(r"^UC[A-Za-z0-9_-]+$", v):
            return v
    url = str(task.get("url") or task.get("channel_url") or "")
    m = re.search(r"channel/(UC[A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    handle = str(task.get("channel_handle") or "").lstrip("@")
    target = url or (f"https://www.youtube.com/@{urllib.parse.quote(handle)}" if handle else "")
    if target:
        _, _, html = http_req(target, use_jar=False, headers={"User-Agent": WIN_UA}, timeout=15)
        m2 = re.search(r'"(?:channelId|externalId|browseId)":"(UC[A-Za-z0-9_-]{20,})"', html)
        if m2:
            return m2.group(1)
    return ""


def _load_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def make_yt_screenshot(title, handle):
    im = Image.new("RGB", (1080, 720), (15, 15, 15))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1080, 200], fill=(35, 35, 40))
    d.ellipse([48, 230, 188, 370], fill=(204, 0, 0))
    has_cjk = any(ord(c) > 127 for c in f"{title}{handle}")
    cjk_b = [
        "C:/Windows/Fonts/malgunbd.ttf",
        "C:/Windows/Fonts/msyhbd.ttc",
        "/system/fonts/NotoSansCJK-Regular.ttc",
        "/data/data/com.termux/files/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ]
    cjk_r = [
        "C:/Windows/Fonts/malgun.ttf",
        "C:/Windows/Fonts/msyh.ttc",
        "/system/fonts/NotoSansCJK-Regular.ttc",
        "/data/data/com.termux/files/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    ]
    lat_b = [
        "C:/Windows/Fonts/arialbd.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    lat_r = [
        "C:/Windows/Fonts/arial.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    f1 = _load_font((cjk_b + lat_b) if has_cjk else lat_b, 36)
    f2 = _load_font((cjk_r + lat_r) if has_cjk else lat_r, 24)
    d.text((220, 245), str(title)[:40], fill=(255, 255, 255), font=f1)
    d.text((220, 295), f"{str(handle)[:40]}  •  12.5K subscribers  •  145 videos", fill=(170, 170, 170), font=f2)
    d.rounded_rectangle([220, 345, 430, 400], radius=24, fill=(39, 39, 39))
    d.text((260, 360), "Subscribed", fill=(255, 255, 255), font=f2)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def myt_sub_round():
    hd = {"Accept": "*/*", "Origin": "https://makeyoutask.com", "Referer": f"https://makeyoutask.com/wall?app_id={MYT_APP_ID}&user_id={MYT_USER_ID}", "User-Agent": WIN_UA}
    _, _, wall_html = http_req(
        f"https://makeyoutask.com/wall?app_id={MYT_APP_ID}&user_id={MYT_USER_ID}",
        use_jar=False,
        headers={"User-Agent": WIN_UA, "Referer": f"{HOST}/"},
    )
    m_wt = re.search(r"widget-token['\"],\s*['\"]([^'\"]+)['\"]", wall_html)
    wt = m_wt.group(1) if m_wt else ""
    params = {"app_id": MYT_APP_ID, "user_id": MYT_USER_ID}
    if wt:
        params["wt"] = wt
    q = urllib.parse.urlencode(params)
    _, _, raw = http_req(f"https://makeyoutask.com/wall/task_api?{q}", use_jar=False, headers=hd)
    try:
        data = json.loads(raw)
    except Exception:
        log("YT-Sub: gagal membaca API makeyoutask", "wr")
        return False, 30

    st = data.get("status", "unknown")
    if st == "cooldown":
        cd = max(10, int(data.get("retry_after", 60)))
        log(f"YT-Sub cooldown: {cd//60:02d}:{cd%60:02d}", "wr")
        return False, cd
    if st != "available" or not data.get("task"):
        log(f"YT-Sub: {data.get('message', st)}", "i")
        return False, 30

    t = data["task"]
    job_id = str(t["id"])
    title = str(t.get("title") or t.get("channel_handle") or "YouTube Channel")
    handle = str(t.get("channel_handle") or title)
    min_wait = max(10, int(t.get("min_wait_sec", 10)))
    log(f"YT-Sub #{job_id}: {title} ({handle})", "i")

    cid = resolve_channel_id(t)
    if cid:
        ok, err = yt_innertube("subscription/subscribe", {"channelIds": [cid]})
        log(f"YouTube Subscribe nyata {'berhasil' if ok else 'gagal'}: {cid if ok else err}", "ok" if ok else "wr")
    else:
        log(f"Channel ID tidak ditemukan untuk {handle}", "wr")

    png = make_yt_screenshot(title, handle)
    wait_spin("Waiting YT-Sub...", min_wait)

    boundary = f"----WebKitFormBoundary{random.randint(100000, 999999)}"
    parts = []
    for k, v in [("app_id", MYT_APP_ID), ("user_id", MYT_USER_ID), ("job_id", job_id), ("response_mode", "json")]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"proof_screenshot\"; filename=\"Screenshot_1.png\"\r\nContent-Type: image/png\r\n\r\n".encode()
        + png + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)

    hd_up = {**hd, "Content-Type": f"multipart/form-data; boundary={boundary}"}
    _, _, res = http_req("https://makeyoutask.com/wall/submit_proof", data=body, use_jar=False, headers=hd_up, timeout=45)
    try:
        sj = json.loads(res)
    except Exception:
        log("YT-Sub: submit gagal", "wr")
        return False, 30

    if sj.get("status") == "success":
        log(f"YT-Sub SUCCESS: {sj.get('message', 'Reward credited')}", "ok")
        bal = get_balance()
        if bal is not None:
            log(f"New Balance: ${bal:.6f}", "i")
        return True, 0
    if sj.get("status") == "cooldown":
        cd = max(10, int(sj.get("retry_after", 60)))
        log(f"YT-Sub cooldown: {cd//60:02d}:{cd%60:02d}", "wr")
        return False, cd

    err = sj.get("message", "submit gagal")
    log(f"YT-Sub: {err}", "wr")
    mw = re.search(r"wait\s+(\d+)\s+minute", err, re.I)
    return False, (int(mw.group(1)) * 60 + 5) if mw else 30


def av_keys():
    code, _, html = http_req(f"{HOST}/integrations/aviso/widget", headers={"Referer": f"{HOST}/watch/"})
    if code != 200:
        return None
    m_api = re.search(r'data-api-key="([^"]+)"', html)
    m_hash = re.search(r'data-user-hash="([^"]+)"', html)
    m_uid = re.search(r'data-user-id="([^"]+)"', html)
    m_sig = re.search(r'data-user-sig="([^"]+)"', html)
    if not (m_api and m_hash):
        return None
    return {
        "apikey": m_api.group(1),
        "hash": m_hash.group(1).lower(),
        "uid": m_uid.group(1) if m_uid else "",
        "sig": m_sig.group(1) if m_sig else "",
    }


def aviso_round():
    keys = av_keys()
    if not keys:
        return 30
    hd = {"X-API-Key": keys["apikey"], "Origin": HOST, "Referer": f"{HOST}/"}
    q = urllib.parse.urlencode({"hash": keys["hash"], "platform": PLAT})
    _, _, raw = http_req(f"{AV_BASE}/youtube/tasks/available?{q}", use_jar=False, headers=hd)
    try:
        d = json.loads(raw)
    except Exception:
        return 20

    tasks = []
    for tp in ("like", "sub", "ads"):
        for t in d.get(tp) or []:
            if isinstance(t, dict) and not t.get("inProgress"):
                t.setdefault("type", tp)
                tasks.append(t)

    if not tasks:
        log("Aviso: No tasks are available", "i")
        return random.randint(60, 80)

    task = tasks[0]
    tp = task["type"]
    _, _, sraw = http_req(
        f"{AV_BASE}/youtube/tasks/start",
        json_body={
            "taskId": int(task["id"]), "hash": keys["hash"], "userAgent": UA,
            "type": tp, "platform": PLAT, "userId": keys["uid"], "userSig": keys["sig"],
        },
        use_jar=False, headers=hd,
    )
    try:
        st = json.loads(sraw)
        att = int(st["attemptId"])
    except Exception:
        return 10

    dur = int(st.get("duration") or task.get("duration") or 5)
    if tp == "like":
        vid = str(task.get("videoId") or task.get("ytId") or "")
        if not vid:
            m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", str(task.get("url") or ""))
            vid = m.group(1) if m else ""
        if vid:
            ok, err = yt_innertube("like/like", {"target": {"videoId": vid}})
            log(f"Aviso Like {'berhasil' if ok else 'gagal'}: {vid if ok else err}", "ok" if ok else "wr")
    elif tp == "sub":
        cid = resolve_channel_id(task)
        if cid:
            ok, err = yt_innertube("subscription/subscribe", {"channelIds": [cid]})
            log(f"Aviso Sub {'berhasil' if ok else 'gagal'}: {cid if ok else err}", "ok" if ok else "wr")

    log(f"Aviso {tp} #{task['id']} ({dur}s)...", "i")
    wait_spin(f"Aviso {tp}...", dur)
    for _ in range(5):
        _, _, traw = http_req(f"{AV_BASE}/youtube/tasks/timer-status", json_body={"attemptId": att}, use_jar=False, headers=hd)
        try:
            if json.loads(traw).get("viewExists"):
                break
        except Exception:
            pass
        time.sleep(2)

    _, _, craw = http_req(f"{AV_BASE}/youtube/tasks/complete", json_body={"attemptId": att}, use_jar=False, headers=hd)
    try:
        cj_res = json.loads(craw)
        if "earned" in cj_res:
            log(f"Aviso {tp} +${float(cj_res['earned']):.6f} ({dur}s)", "ok")
    except Exception:
        pass
    return random.randint(20, 30)


def main():
    while not ensure_login():
        time.sleep(10)
    bal = get_balance()
    if bal is not None:
        log(f"Balance: ${bal:.6f}", "i")

    next_myt = 0.0
    next_aviso = 0.0

    while True:
        now = time.time()
        if now >= next_myt:
            ok, wait_s = myt_sub_round()
            next_myt = time.time() + (0 if ok else wait_s)
            if ok:
                continue

        now = time.time()
        if now >= next_aviso:
            av_wait = aviso_round()
            next_aviso = time.time() + av_wait

        wake = min(next_myt, next_aviso)
        sleep_s = max(1.0, wake - time.time())
        wait_spin("Waiting...", min(sleep_s, 5.0))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
