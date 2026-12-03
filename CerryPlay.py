import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cherry_config.json")

BASE = "https://api.cherryearn.site/api"
INIT_DATA = (
    "query_id=AAF4zmsABAAAAHjOawASc-4m&user=%7B%22id%22%3A8596999800%2C%22first_name%22%3A%22Rizka%20Cindranita%22"
    "%2C%22last_name%22%3A%22Kurnia%20Dewi%22%2C%22username%22%3A%22rizka91%22%2C%22language_code%22%3A%22id%22"
    "%2C%22allows_write_to_pm%22%3Atrue%2C%22photo_url%22%3A%22https%3A%5C%2F%5C%2Ft.me%5C%2Fi%5C%2Fuserpic%5C%2F320"
    "%5C%2F-dtvZtiqnDaJzX-Oj8u0Q0gxu52YNCDTD8mP9AXqG_MFg8vlUx9w_rdZbCrRJUnm.svg%22%7D&auth_date=1796299034"
    "&signature=0TUwqDl_oLTULpGyIjk_hilvGoPfx3WcggY6_mdll1qbGSXhztCaVPRg8dASq_1ssXU1JpJkNfw0VF-I4qLmDw"
    "&hash=6b0d1ad510bff4ec27b74ac659d530db0343d29d4c358e0ca076dac7514e8c01"
)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Origin": "https://cherryearn.site",
    "Referer": "https://cherryearn.site/",
    "Authorization": f"tma {INIT_DATA}",
    "x-device": "08feea60c8e6eb6f46a45d3940904f3255b5",
}


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def get_reward(res):
    if isinstance(res, dict):
        return res.get("reward") or res.get("prize") or res.get("amount") or 0
    return 0


def call(method, path, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    h = dict(HEADERS)
    if body is not None:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            txt = resp.read().decode("utf-8", errors="ignore")
            return resp.status, json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {"error": txt}
    except Exception as e:
        return 0, {"error": str(e)}


def do_ad_task(tid, title=""):
    c, start_res = call("POST", "/ads/start", {"placement": "task", "ref": tid})
    if c == 429:
        time.sleep(3)
        c, start_res = call("POST", "/ads/start", {"placement": "task", "ref": tid})
    if c != 200 or not isinstance(start_res, dict) or not start_res.get("token"):
        return False
    token = start_res["token"]
    wait_s = max(int(start_res.get("min_watch", 5)), 5)
    time.sleep(wait_s + 1)
    call("POST", "/ads/click", {"token": token, "count": 1})
    c2, comp = call("POST", "/ads/complete", {"token": token, "shown": 1, "clicks": 1})
    if c2 != 200:
        return False
    c3, clm = call("POST", f"/tasks/{tid}/claim", {})
    if c3 == 200:
        label = f" ({title})" if title else ""
        log(f"✅ Ad Task #{tid}{label} | +{get_reward(clm)} poin ({wait_s}s)")
        return True
    return False


def run_cycle():
    code, data = call("GET", "/bootstrap")
    if code != 200:
        log(f"Bootstrap gagal ({code}): {data}")
        return False

    user = data.get("user", {})
    streak_info = user.get("streak", {})
    streak_cnt = streak_info.get("count", 0) if isinstance(streak_info, dict) else 0
    log(f"🍒 Saldo: {user.get('balance', 0)} | 🎡 Spin: {user.get('spins', 0)} | 🔥 Streak: {streak_cnt}")
    claimed_anything = False

    log("🔍 [1/6] Cek Daily Streak & Lucky Spin...")
    # 1. Streak claim
    c, res = call("POST", "/streak/claim", {})
    if c == 200:
        log(f"🔥 Daily Streak | +{get_reward(res)} poin")
        claimed_anything = True

    # 2. Spin until 0 (including watching ads for extra spins)
    for _ in range(15):
        c, res = call("POST", "/spin", {})
        if c == 200:
            log(f"🎡 Lucky Spin | +{get_reward(res)} poin")
            claimed_anything = True
            time.sleep(1)
        else:
            # Try watching an ad for extra spin
            c_ad, st_ad = call("POST", "/ads/start", {"placement": "spin"})
            if c_ad == 200 and isinstance(st_ad, dict) and st_ad.get("token"):
                time.sleep(max(int(st_ad.get("min_watch", 5)), 5) + 1)
                call("POST", "/ads/click", {"token": st_ad["token"], "count": 1})
                c_cp, _ = call("POST", "/ads/complete", {"token": st_ad["token"], "shown": 1, "clicks": 1})
                if c_cp == 200:
                    log("📺 Ad-Spin | Dapat tambahan spin!")
                    claimed_anything = True
                    continue
            break

    log("📋 [2/6] Cek Tasks (Ad-Task & Wait-Task)...")
    # 3. Tasks (both ad-tasks and wait-tasks)
    now_ms = int(time.time() * 1000)
    for t in data.get("tasks", []):
        if not isinstance(t, dict):
            continue
        tid = t.get("id")
        if not tid or t.get("claimed") or t.get("done"):
            continue
        if t.get("left") == 0 or (t.get("next_at") and t["next_at"] > now_ms):
            continue
        title = t.get("title") or t.get("name") or ""
        # Repeat ad-task if repeatable until limit/cooldown
        ad_done = False
        for _ in range(5):
            if do_ad_task(tid, title):
                claimed_anything = True
                ad_done = True
                time.sleep(2)
            else:
                break
        if ad_done:
            continue
        c_st, st_res = call("POST", f"/tasks/{tid}/start", {})
        if c_st == 200:
            wait_s = st_res.get("wait", 10) if isinstance(st_res, dict) else 10
            time.sleep(min(max(int(wait_s), 1), 20) + 1)
            call("POST", f"/tasks/{tid}/verify", {})
            c_cl, cl_res = call("POST", f"/tasks/{tid}/claim", {})
            if c_cl == 200:
                log(f"[TASK {tid}] Claimed! {cl_res}")
                claimed_anything = True

    log("🎁 [3/6] Cek Achievements, Pending, Friends & Share...")
    # 4. Achievements
    for a in data.get("achievements", []):
        if isinstance(a, dict) and a.get("code") and not a.get("claimed"):
            acode = a["code"]
            c, res = call("POST", f"/achievements/{acode}/claim", {})
            if c == 200:
                log(f"[ACHIEVEMENT {acode}] Claimed! {res}")
                claimed_anything = True

    # 5. Pending, Friends, Share
    for p in data.get("pending", []):
        if isinstance(p, dict) and p.get("id"):
            pid = p["id"]
            for _ in range(4):
                c, res = call("POST", f"/pending/{pid}/claim", {})
                if c == 200:
                    log(f"🎁 Pending #{pid} | +{get_reward(res)} poin")
                    claimed_anything = True
                    break
                if c == 409:
                    break
                if c == 428:
                    c_ad, st_ad = call("POST", "/ads/start", {"placement": "claim", "ref": pid})
                    if c_ad == 429:
                        time.sleep(4)
                        c_ad, st_ad = call("POST", "/ads/start", {"placement": "claim", "ref": pid})
                    if c_ad == 200 and isinstance(st_ad, dict) and st_ad.get("token"):
                        time.sleep(max(int(st_ad.get("min_watch", 5)), 5) + 1)
                        call("POST", "/ads/click", {"token": st_ad["token"], "count": 1})
                        call("POST", "/ads/complete", {"token": st_ad["token"], "shown": 1, "clicks": 1})
                        time.sleep(2)
                        continue
                log(f"⚠️ Pending #{pid} gagal ({c}): {res}")
                break

    c, res = call("POST", "/friends/claim", {})
    if c == 200 and isinstance(res, dict) and res.get("claimed"):
        log(f"[FRIENDS] Claimed! {res}")
        claimed_anything = True

    for r in data.get("share", []):
        if isinstance(r, dict) and r.get("id"):
            rid = r["id"]
            c, res = call("POST", f"/share/{rid}/claim", {})
            if c == 200:
                log(f"[SHARE {rid}] Claimed! {res}")
                claimed_anything = True

    log("📺 [4/6] Cek AGTask...")
    # 6. AGTask (Adsgram Task)
    for _ in range(15):
        c, st = call("POST", "/ads/start", {"placement": "agtask"})
        if c != 200 or not isinstance(st, dict) or not st.get("token"):
            break
        time.sleep(11)
        c2, comp = call("POST", "/ads/complete", {"token": st["token"]})
        if c2 == 200:
            log(f"📺 AGTask | +{get_reward(comp)} poin")
            claimed_anything = True
        else:
            break

    log("🎮 [5/6] Cek Games...")
    # 7. Games until plays_left == 0 (with ad double if available)
    for g in data.get("games", []):
        if not isinstance(g, dict):
            continue
        gcode = g.get("code")
        plays_left = g.get("plays_left", 0)
        if not gcode or plays_left <= 0:
            continue
        for _ in range(plays_left):
            # Try game_double ad before/for game
            c_gd, st_gd = call("POST", "/ads/start", {"placement": "game_double"})
            if c_gd == 200 and isinstance(st_gd, dict) and st_gd.get("token"):
                time.sleep(max(int(st_gd.get("min_watch", 5)), 5) + 1)
                call("POST", "/ads/click", {"token": st_gd["token"], "count": 1})
                call("POST", "/ads/complete", {"token": st_gd["token"], "shown": 1, "clicks": 1})

            c, start_res = call("POST", f"/games/{gcode}/start", {"difficulty": "hard"})
            if c != 200 or not isinstance(start_res, dict) or not start_res.get("session"):
                break
            time.sleep(4)
            c2, fin_res = call("POST", "/games/finish", {"session": start_res["session"], "score": 9999})
            if c2 == 200:
                log(f"🎮 Game {gcode} | +{get_reward(fin_res)} poin")
                claimed_anything = True
                # Immediately claim pending if game created one
                if isinstance(fin_res, dict) and isinstance(fin_res.get("pending"), dict) and fin_res["pending"].get("id"):
                    pid = fin_res["pending"]["id"]
                    for _ in range(4):
                        cp, rp = call("POST", f"/pending/{pid}/claim", {})
                        if cp == 200:
                            log(f"🎁 Pending Game #{pid} | +{get_reward(rp)} poin")
                            break
                        if cp == 409:
                            break
                        if cp == 428:
                            c_ad, st_ad = call("POST", "/ads/start", {"placement": "claim", "ref": pid})
                            if c_ad == 429:
                                time.sleep(4)
                                c_ad, st_ad = call("POST", "/ads/start", {"placement": "claim", "ref": pid})
                            if c_ad == 200 and isinstance(st_ad, dict) and st_ad.get("token"):
                                time.sleep(max(int(st_ad.get("min_watch", 5)), 5) + 1)
                                call("POST", "/ads/click", {"token": st_ad["token"], "count": 1})
                                call("POST", "/ads/complete", {"token": st_ad["token"], "shown": 1, "clicks": 1})
                                time.sleep(2)
                                continue
                        break
            else:
                log(f"⚠️ Game {gcode} gagal ({c2}): {fin_res}")
                break

    return claimed_anything


def load_cherry_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"init_data": INIT_DATA, "yt_cookie": "", "aviso": {}}


def save_cherry_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)


def yt_sapisid_auth(cookie_str):
    sapisid = ""
    for part in cookie_str.split(";"):
        k, _, v = part.strip().partition("=")
        if k in ("SAPISID", "__Secure-3PAPISID"):
            sapisid = v
            break
    ts = int(time.time())
    digest = hashlib.sha1(f"{ts} {sapisid} https://www.youtube.com".encode()).hexdigest()
    return f"SAPISIDHASH {ts}_{digest}"


def yt_post_innertube(endpoint, payload, cookie_str):
    data = json.dumps(payload).encode("utf-8")
    hd = {
        "Cookie": cookie_str,
        "Authorization": yt_sapisid_auth(cookie_str),
        "Origin": "https://www.youtube.com",
        "Referer": "https://www.youtube.com/",
        "Content-Type": "application/json",
        "User-Agent": HEADERS["User-Agent"],
        "X-Origin": "https://www.youtube.com",
    }
    req = urllib.request.Request(f"https://www.youtube.com/youtubei/v1/{endpoint}", data=data, headers=hd, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status == 200
    except Exception:
        return False


def aviso_req(method, url, headers, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            txt = resp.read().decode("utf-8", errors="ignore")
            return json.loads(txt) if txt else {}
    except Exception:
        return {}


def live_wait(seconds, prefix="⏳ Watching"):
    for s in range(int(seconds), 0, -1):
        sys.stdout.write(f"\r[{datetime.now().strftime('%H:%M:%S')}] {prefix} ({s}s)   ")
        sys.stdout.flush()
        time.sleep(1)
    sys.stdout.write("\r" + " " * 60 + "\r")
    sys.stdout.flush()


def run_aviso_cherry(yt_cookie=""):
    c, id_data = call("GET", "/aviso/identity")
    if c != 200 or not isinstance(id_data, dict) or not id_data.get("apiKey"):
        return
    aviso_conf = {
        "api_key": id_data["apiKey"],
        "hash": id_data["userHash"],
        "user_id": id_data["userId"],
        "user_sig": id_data["userSig"],
    }
    aviso_hd = {
        "Content-Type": "application/json",
        "x-api-key": aviso_conf["api_key"],
        "Origin": "https://cherryearn.site",
        "Referer": "https://cherryearn.site/",
        "User-Agent": HEADERS["User-Agent"],
        "Accept": "*/*",
    }
    avail = aviso_req("GET", f"https://aviso.bz/api/v1/youtube/tasks/available?hash={aviso_conf['hash']}&platform=Win32", aviso_hd)
    ads = avail.get("ads", [])
    likes = avail.get("like", [])
    subs = avail.get("sub", [])
    if not ads and not likes and not subs:
        return

    log(f"📺 Aviso: {len(ads)} video, {len(likes)} like, {len(subs)} sub")
    for t in ads:
        st = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/start", aviso_hd, {
            "taskId": t["id"], "hash": aviso_conf["hash"], "type": "ads",
            "platform": "Win32", "userId": aviso_conf["user_id"], "userSig": aviso_conf["user_sig"]
        })
        att_id = st.get("attemptId")
        if not att_id:
            continue
        dur = int(t.get("duration", 10))
        aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/timer-status", aviso_hd, {"attemptId": att_id, "action": "start"})
        live_wait(dur + 3, f"⏳ Watching Video #{t['id']}")
        comp = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/timer-status", aviso_hd, {"attemptId": att_id, "action": "complete", "watchedTime": dur})
        if comp.get("status") in ("good", "verified", "need_check", "success"):
            aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/timer-status", aviso_hd, {"attemptId": att_id, "action": "check"})
            fin = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/complete", aviso_hd, {"attemptId": att_id})
            if fin.get("earned") or fin.get("success"):
                log(f"✅ Aviso Video #{t['id']} | +{fin.get('earned', t.get('amount', 0))} Cherry ({dur}s)")

    if (likes or subs) and not yt_cookie:
        log("⚠️ Cookie YouTube kosong (isi di menu [2]), skip Aviso like/sub.")
        return

    ctx = {"client": {"clientName": "WEB", "clientVersion": "2.20240101.00.00"}}
    for lt in likes:
        st = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/start", aviso_hd, {
            "taskId": lt["id"], "hash": aviso_conf["hash"], "type": "like",
            "platform": "Win32", "userId": aviso_conf["user_id"], "userSig": aviso_conf["user_sig"]
        })
        att_id = st.get("attemptId")
        m_vid = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", st.get("url", ""))
        if att_id and m_vid and yt_post_innertube("like/like", {"context": ctx, "target": {"videoId": m_vid.group(1)}}, yt_cookie):
            live_wait(4, f"👍 Liking #{lt['id']}")
            fin = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/complete", aviso_hd, {"attemptId": att_id})
            log(f"👍 Aviso Like #{lt['id']} | {fin}")

    for sb in subs:
        st = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/start", aviso_hd, {
            "taskId": sb["id"], "hash": aviso_conf["hash"], "type": "sub",
            "platform": "Win32", "userId": aviso_conf["user_id"], "userSig": aviso_conf["user_sig"]
        })
        att_id = st.get("attemptId")
        ch_id = st.get("channelId")
        if att_id and ch_id and yt_post_innertube("subscription/subscribe", {"context": ctx, "channelIds": [ch_id]}, yt_cookie):
            live_wait(4, f"🔔 Subscribing #{sb['id']}")
            fin = aviso_req("POST", "https://aviso.bz/api/v1/youtube/tasks/complete", aviso_hd, {"attemptId": att_id})
            log(f"🔔 Aviso Sub #{sb['id']} | {fin}")


def login_telethon(cfg):
    try:
        from telethon.sync import TelegramClient
        from telethon.tl.functions.messages import RequestWebViewRequest
        from urllib.parse import unquote
    except ImportError:
        log("❌ Library telethon belum terinstall (pip install telethon).")
        return
    phone = input("No HP Telegram (contoh +628123456789): ").strip()
    if not phone:
        return
    import asyncio
    api_id = 2040
    api_hash = "b18441a1ff607e10a989891a5462e627"
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    client = TelegramClient("cherry_session", api_id, api_hash, loop=loop)
    client.start(phone=phone)
    with client:
        bot = client.get_entity("CherryEarnBot")
        res = client(RequestWebViewRequest(peer=bot, bot=bot, platform="android", url="https://cherryearn.site/"))
        m = re.search(r"tgWebAppData=([^&]+)", res.url)
        if m:
            init_data = unquote(m.group(1))
            cfg["init_data"] = init_data
            HEADERS["Authorization"] = f"tma {init_data}"
            save_cherry_config(cfg)
            log("✅ Login Telethon berhasil & init_data tersimpan!")


def refresh_init_data_from_session(cfg):
    if not os.path.exists("cherry_session.session"):
        return False
    try:
        import asyncio
        from telethon.sync import TelegramClient
        from telethon.tl.functions.messages import RequestWebViewRequest
        from urllib.parse import unquote
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        client = TelegramClient("cherry_session", 2040, "b18441a1ff607e10a989891a5462e627", loop=loop)
        with client:
            bot = client.get_entity("CherryEarnBot")
            res = client(RequestWebViewRequest(peer=bot, bot=bot, platform="android", url="https://cherryearn.site/"))
            m = re.search(r"tgWebAppData=([^&]+)", res.url)
            if m:
                init_data = unquote(m.group(1))
                cfg["init_data"] = init_data
                HEADERS["Authorization"] = f"tma {init_data}"
                save_cherry_config(cfg)
                log("✅ Auto-refresh init_data via Telethon berhasil!")
                return True
    except Exception as e:
        log(f"⚠️ Gagal auto-refresh init_data: {e}")
    return False


def start_bot_loop(cfg):
    once = "--once" in sys.argv
    end_time = time.time() + 24 * 3600
    log("Memulai CherryEarn Auto-Claim & Aviso (24 jam loop)...")
    while time.time() < end_time:
        try:
            did_claim = run_cycle()
            run_aviso_cherry(cfg.get("yt_cookie", ""))
        except Exception as e:
            log(f"Error cycle: {e}")
            did_claim = False
        if once:
            break
        sleep_s = 10 if did_claim else 60
        log(f"Menunggu {sleep_s} detik sebelum cycle berikutnya...")
        time.sleep(sleep_s)
    log("Selesai.")


def main():
    cfg = load_cherry_config()
    if cfg.get("init_data"):
        HEADERS["Authorization"] = f"tma {cfg['init_data']}"

    if "--once" in sys.argv:
        start_bot_loop(cfg)
        return

    while True:
        os.system("cls" if os.name == "nt" else "clear")
        yt_stat = "Terisi" if cfg.get("yt_cookie") else "Kosong"
        init_stat = "Terisi" if cfg.get("init_data") else "Kosong"
        print("==============================================")
        print("       CHERRYEARN AUTO BOT + AVISO")
        print("==============================================")
        print(f" [1] Login InitData ({init_stat})")
        print(f" [2] Cookie YouTube ({yt_stat})")
        print(" [3] Start Bot")
        print(" [4] Exit")
        print("==============================================")
        opt = input(" Pilih > ").strip()

        if opt == "1":
            new_init = input("\nPaste InitData Telegram > ").strip()
            if new_init:
                cfg["init_data"] = new_init
                HEADERS["Authorization"] = f"tma {new_init}"
                save_cherry_config(cfg)
                log("✅ InitData berhasil disimpan!")
            time.sleep(2)
        elif opt == "2":
            new_yt = input("\nPaste Cookie YouTube > ").strip()
            if new_yt:
                cfg["yt_cookie"] = new_yt
                save_cherry_config(cfg)
                log("✅ Cookie YouTube berhasil disimpan!")
            time.sleep(2)
        elif opt == "3":
            start_bot_loop(cfg)
            input("\nTekan Enter untuk kembali...")
        elif opt == "4":
            sys.exit(0)


if __name__ == "__main__":
    main()
