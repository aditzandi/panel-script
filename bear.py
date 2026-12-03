"""Bear Farm (@BEAR_FARM_1_BOT) Termux-ready pure HTTP bot: Telethon + Requests (Tanpa Chrome)."""

import argparse
import asyncio
import json
import os
import re
import time
import urllib.parse
import uuid
from datetime import datetime
from pathlib import Path

import requests
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.tl.functions.messages import RequestWebViewRequest

APP_HOST = "bear-farm-earn.vercel.app"
BASE_URL = f"https://{APP_HOST}"
BOT_USERNAME = "@BEAR_FARM_1_BOT"
BASE_DIR = Path(__file__).resolve().parent
SESSION_PATH = str(BASE_DIR / "bear_farm")

DEFAULT_API_ID = 2040
DEFAULT_API_HASH = "b18441a1ff607e10a989891a5462e627"

# TanStack Start Server Function hashes
FN_TELEGRAM_AUTH = "2c379c75fa292b89253528e5ee73f52656de269d4a9d966c2444de977adb0ad8"
FN_BOOTSTRAP = "0080a9f8f37a33f0f31aea250c2e5a26eb2275b0ee81539734c88f043b02d27e"
FN_START_MINING = "51001127d2841954e52faa4dae76ba7ed73472426afdaf8bb49e99d3b2a1eccd"
FN_CLAIM_MINING = "d106d734f354f62a2775e42e54830e22861f1b258d2a749a14274613faedfd5a"
FN_CLAIM_DAILY = "8b669e695d7e2f3b7fa6cab3bd2d02a061d3a80b7bba527b92982c26cc419c4b"
FN_LIST_ADS = "54a88f095ea0d19b4ed27ee8085256509762083f30e4f958c04889e1547a11d1"
FN_START_AD = "0b76905a13ed6ce5c27631b7e7b585e66efa850973b86691aa0a45a748eacbb4"
FN_CLAIM_AD = "3f0f7204101d0fee028a1e5196d493209824ff1e53541ca257c65d825ae41367"


def log(msg: str) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {msg}", flush=True)


def load_telethon_config() -> tuple[int, str]:
    api_id = os.environ.get("TG_API_ID") or DEFAULT_API_ID
    api_hash = os.environ.get("TG_API_HASH") or DEFAULT_API_HASH
    return int(api_id), str(api_hash)


async def telethon_get_init_data() -> str:
    """Login via Telethon (No HP -> OTP) and extract tgWebAppData."""
    api_id, api_hash = load_telethon_config()
    client = TelegramClient(SESSION_PATH, api_id, api_hash)
    await client.connect()

    if not await client.is_user_authorized():
        phone = input("Masukkan No HP Telegram (contoh +628123456789): ").strip()
        await client.send_code_request(phone)
        otp = input("Masukkan kode OTP dari Telegram: ").strip()
        try:
            await client.sign_in(phone, otp)
        except SessionPasswordNeededError:
            pw = input("Akun memakai 2FA. Masukkan password 2FA: ").strip()
            await client.sign_in(password=pw)

    me = await client.get_me()
    log(f"[TELETHON] Login berhasil: {me.first_name} (@{me.username or me.id})")

    res = await client(
        RequestWebViewRequest(
            peer=BOT_USERNAME,
            bot=BOT_USERNAME,
            platform="android",
            url=f"{BASE_URL}/",
        )
    )
    await client.disconnect()

    frag = urllib.parse.urlparse(res.url).fragment
    init_data = urllib.parse.parse_qs(frag).get("tgWebAppData", [""])[0]
    if not init_data:
        raise RuntimeError("Gagal mengambil tgWebAppData dari Telegram WebView.")
    return init_data


def _seroval_encode_node(val, counter: list[int]):
    if val is None:
        return {"t": 2}
    if isinstance(val, bool):
        return {"t": 3 if val else 4}
    if isinstance(val, (int, float)):
        return {"t": 0, "s": val}
    if isinstance(val, str):
        return {"t": 1, "s": val}
    if isinstance(val, list):
        idx = counter[0]
        counter[0] += 1
        return {"t": 9, "i": idx, "a": [_seroval_encode_node(x, counter) for x in val], "o": 0}
    if isinstance(val, dict):
        idx = counter[0]
        counter[0] += 1
        keys = list(val.keys())
        vals = [_seroval_encode_node(val[k], counter) for k in keys]
        return {"t": 10, "i": idx, "p": {"k": keys, "v": vals}, "o": 0}
    return {"t": 1, "s": str(val)}


def seroval_encode_payload(data: dict) -> dict:
    counter = [0]
    root = _seroval_encode_node({"data": data}, counter)
    return {"t": root, "f": 127, "m": []}


def seroval_decode(node, refs=None):
    if refs is None:
        refs = {}
    if not isinstance(node, dict):
        return node
    if "t" in node and "f" in node and isinstance(node["t"], dict):
        return seroval_decode(node["t"], refs)
    t = node.get("t")
    if t in (0, 1):
        return node.get("s")
    if t == 2:
        return None
    if t == 3:
        return True
    if t == 4:
        return False
    if t == 9:
        arr = [seroval_decode(x, refs) for x in node.get("a", [])]
        if "i" in node:
            refs[node["i"]] = arr
        return arr
    if t == 10:
        p = node.get("p", {})
        keys = p.get("k", [])
        vals = p.get("v", [])
        obj = {}
        if "i" in node:
            refs[node["i"]] = obj
        for k, v in zip(keys, vals):
            obj[k] = seroval_decode(v, refs)
        return obj
    if t == 11 and "i" in node:
        return refs.get(node["i"])
    return node


class BearFarmHTTP:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
            "Accept": "application/x-tss-framed, application/x-ndjson, application/json",
            "Content-Type": "application/json",
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/",
            "x-tsr-serverfn": "true",
        })
        self.token = ""
        self.device_id = str(uuid.uuid4())

    def call_fn(self, fn_hash: str, data: dict) -> dict:
        payload = seroval_encode_payload(data)
        r = self.session.post(f"{BASE_URL}/_serverFn/{fn_hash}", json=payload, timeout=20)
        text = r.text.strip()
        last_obj = None
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
                decoded = seroval_decode(parsed)
                if isinstance(decoded, dict):
                    last_obj = decoded
            except Exception:
                pass
        if r.status_code >= 400:
            err_msg = last_obj.get("message") if isinstance(last_obj, dict) else text[:200]
            raise RuntimeError(f"HTTP {r.status_code}: {err_msg}")
        if isinstance(last_obj, dict) and "result" in last_obj:
            return last_obj["result"] if last_obj["result"] is not None else {}
        return last_obj if last_obj is not None else {}

    def login(self, init_data: str) -> dict:
        res = self.call_fn(FN_TELEGRAM_AUTH, {
            "initData": init_data,
            "startParam": "",
            "deviceId": self.device_id,
        })
        self.token = res.get("token", "")
        if not self.token:
            raise RuntimeError(f"Login gagal: {res}")
        return res

    def bootstrap(self) -> dict:
        return self.call_fn(FN_BOOTSTRAP, {"token": self.token})

    def claim_daily(self) -> bool:
        try:
            res = self.call_fn(FN_CLAIM_DAILY, {"token": self.token})
            log(f"[DAILY] ✓ Berhasil claim Daily! +{res.get('awarded', '?')} BFT | Streak: {res.get('streak', '?')} | Balance: {res.get('balance', '?')} BFT")
            return True
        except Exception as e:
            if "already" in str(e).lower() or "claimed" in str(e).lower():
                log("[DAILY] Sudah diklaim hari ini.")
            else:
                log(f"[DAILY] Belum tersedia ({e})")
            return False

    def _claim_mining(self) -> bool:
        try:
            res = self.call_fn(FN_CLAIM_MINING, {
                "token": self.token,
                "idempotencyKey": str(uuid.uuid4()),
            })
            log(f"[MINING] ✓ Panen berhasil! +{res.get('awarded', '?')} BFT | Balance: {res.get('balance', '?')} BFT")
            return True
        except Exception as e:
            log(f"[MINING] Gagal claim: {e}")
            return False

    def _start_mining(self) -> tuple[bool, str]:
        try:
            res = self.call_fn(FN_START_MINING, {"token": self.token})
            new_ends = res.get("endsAt", 0)
            sisa_m = max(0, int((new_ends - int(time.time() * 1000)) / 60000))
            log(f"[MINING] ✓ Mining dimulai! (Selesai dalam ~{sisa_m} menit)")
            return True, ""
        except Exception as e:
            err = str(e)
            if "active" in err.lower() or "running" in err.lower():
                log("[MINING] Sedang berjalan.")
            else:
                log(f"[MINING] Info start: {e}")
            return False, err

    def handle_mining(self, boot: dict) -> bool:
        changed = False
        mining = boot.get("mining") or (boot.get("user") or {}).get("mining") or {}
        ends_at = mining.get("endsAt") or 0
        now_ms = boot.get("serverTime") or int(time.time() * 1000)

        accrued = mining.get("accrued") or mining.get("amount") or mining.get("current") or 0
        capacity = mining.get("capacity") or mining.get("max") or 100
        status = str(mining.get("status") or "").lower()
        is_ready = (
            (ends_at and now_ms >= ends_at)
            or bool(mining.get("claimable") or mining.get("canClaim") or mining.get("isFull"))
            or (accrued >= capacity)
            or status in ("full", "completed", "complete", "claimable", "ready", "ready_to_claim", "done", "finished")
            or ("claim" in status)
            or ("ready" in status)
        )

        if is_ready:
            if self._claim_mining():
                changed = True
                ends_at = 0

        if not ends_at or is_ready:
            started, err = self._start_mining()
            if started:
                changed = True
            elif "active" not in err.lower() and "running" not in err.lower():
                if self._claim_mining():
                    changed = True
                    if self._start_mining()[0]:
                        changed = True
        else:
            sisa_s = max(0, int((ends_at - now_ms) / 1000))
            jam, rem = divmod(sisa_s, 3600)
            menit, detik = divmod(rem, 60)
            log(f"[MINING] Sedang berjalan — sisa {jam}j {menit}m {detik}d (status={status or '-'}, accrued={accrued})")

        return changed

    def handle_ads(self) -> int:
        try:
            net_res = self.call_fn(FN_LIST_ADS, {"token": self.token})
        except Exception as e:
            log(f"[ADS] Gagal ambil daftar iklan: {e}")
            return 0

        networks = net_res.get("networks", [])
        if net_res.get("adsEnabled") is False or not networks:
            log("[ADS] Fitur iklan sedang nonaktif / tidak ada kartu.")
            return 0

        watched = 0
        for net in networks:
            net_id = net.get("id")
            title = net.get("name") or net.get("title") or net_id
            rem = net.get("remainingToday", 0)
            limit = net.get("dailyLimit", 5)
            done = limit - rem
            if rem <= 0:
                continue

            for _ in range(rem):
                try:
                    st = self.call_fn(FN_START_AD, {"token": self.token, "networkId": net_id})
                    session_id = st.get("sessionId")
                    wait_sec = st.get("waitSeconds", 15)
                    if not session_id:
                        log(f"[ADS] [{title}] Gagal start: {st}")
                        break
                    done += 1
                    log(f"[ADS] Menonton [{title}] ({done}/{limit}) — tunggu {wait_sec}d...")
                    time.sleep(wait_sec + 0.5)
                    cl = self.call_fn(FN_CLAIM_AD, {"token": self.token, "sessionId": session_id})
                    watched += 1
                    log(f"[ADS] ✓ [{title}] +{cl.get('awarded', '?')} BFT! (Total sesi: {watched})")
                    time.sleep(2)
                except Exception as e:
                    log(f"[ADS] [{title}] Berhenti: {e}")
                    break

        if watched == 0:
            log("[ADS] Semua kuota iklan hari ini sudah habis.")
        return watched


def run_bot(once: bool = False, interval_sec: int = 300) -> None:
    init_data = asyncio.run(telethon_get_init_data())
    bot = BearFarmHTTP()
    auth = bot.login(init_data)
    user = auth.get("user", {})
    log(f"[USER] {user.get('firstName', 'User')} | Balance: {user.get('balance', 0)} BFT")

    while True:
        try:
            boot = bot.bootstrap()
            u = boot.get("user", {})
            log(f"=== Siklus Baru | Balance: {u.get('balance', '?')} BFT ===")
            bot.claim_daily()
            bot.handle_mining(boot)
            bot.handle_ads()
        except Exception as e:
            log(f"[ERROR] {e}")
            if "401" in str(e) or "unauthorized" in str(e).lower() or "token" in str(e).lower():
                log("[AUTH] Refresh initData via Telethon...")
                init_data = asyncio.run(telethon_get_init_data())
                bot.login(init_data)

        if once:
            break
        log(f"[WAIT] Menunggu {interval_sec} detik sebelum siklus berikutnya...")
        time.sleep(interval_sec)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bear Farm Bot (Pure HTTP - Termux Ready)")
    parser.add_argument("--once", action="store_true", help="Jalankan 1 siklus lalu keluar")
    parser.add_argument("--interval", type=int, default=300, help="Jeda antar siklus dalam detik (default: 300)")
    args = parser.parse_args()

    print("\n=== BEAR FARM BOT (@BEAR_FARM_1_BOT) [TERMUX / PURE HTTP] ===")
    print("Tanpa Chrome • Tanpa Playwright • Auto Mining & Auto Ads\n")
    run_bot(once=args.once, interval_sec=args.interval)


if __name__ == "__main__":
    main()
