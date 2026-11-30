"""
================================================================================
TREASURE HUNT BOT (@treasure_hunt12_bot) - TELETHON AUTO-CLAIM & AUTO-START
================================================================================
Fitur:
  1. Input Nomor HP -> OTP -> Otomatis Auto-Start!
  2. Auto Refresh WebApp initData via Telethon setiap siklus (tidak akan expired).
  3. Auto Claim Lengkap:
     - [NEW] Auto Collect Mining (TREASURE) setiap kali cooldown selesai (2 jam)
     - Auto Daily Streak Check-in
     - Auto Claim Semua Tasks
     - Auto Watch Ads (15/15)
     - Auto Ad Missions (25/25)
     - Auto Lucky Spin (Dapatkan tiket & putar spin)
  4. Countdown & perkiraan waktu klaim berikutnya ditampilkan di log.
================================================================================
"""

import asyncio
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from telethon import TelegramClient, functions
from telethon.errors import (
    FloodWaitError,
    PhoneNumberInvalidError,
    SessionPasswordNeededError,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SESSIONS_DIR = os.path.join(BASE_DIR, "sessions")
os.makedirs(SESSIONS_DIR, exist_ok=True)

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DEFAULT_CONFIG = {
    "api_id": 38677940,
    "api_hash": "a9a854cf64e92ccb34512a95cdd35279",
    "bot_username": "treasure_hunt12_bot",
    "web_app_url": "https://treasuremine.fun/?v=1",
    "loop_interval_seconds": 300,  # Cek setiap 5 menit
}

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return {**DEFAULT_CONFIG, **json.load(f)}
        except Exception:
            pass
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_CONFIG, f, indent=4)
    return DEFAULT_CONFIG

CONFIG = load_config()
API_ID = CONFIG["api_id"]
API_HASH = CONFIG["api_hash"]
BOT_USERNAME = CONFIG["bot_username"]
BOT_URL = CONFIG["web_app_url"]
BASE_URL = "https://treasuremine.fun"

def log(msg, tag="INFO", phone=None):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prefix = f"[{phone}] " if phone else ""
    print(f"[{ts}] [{tag}] {prefix}{msg}")


# ======================== TELETHON AUTH ========================
async def login_and_get_client(phone):
    if not phone.startswith("+"):
        phone = "+" + phone

    session_path = os.path.join(SESSIONS_DIR, phone)
    client = TelegramClient(session_path, API_ID, API_HASH)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        log(f"Sesi aktif terdeteksi: {me.first_name} (ID: {me.id})", "AUTH", phone)
        return client, me

    print(f"\n[>] Mengirim kode OTP ke nomor {phone}...")
    try:
        await client.send_code_request(phone)
    except Exception as e:
        print(f"[-] Gagal mengirim OTP: {e}")
        await client.disconnect()
        return None, None

    code = input(f"[?] Masukkan kode OTP Telegram ({phone}): ").strip()
    try:
        await client.sign_in(phone, code)
    except SessionPasswordNeededError:
        pwd = input("[?] Masukkan Password 2FA Akun Anda: ").strip()
        await client.sign_in(password=pwd)
    except Exception as e:
        print(f"[-] Gagal login OTP: {e}")
        await client.disconnect()
        return None, None

    me = await client.get_me()
    print(f"\n[+] Login Berhasil! Selamat datang, {me.first_name}")
    return client, me

async def fetch_init_data(client, phone):
    try:
        bot_entity = await client.get_input_entity(BOT_USERNAME)
        web_view = await client(functions.messages.RequestWebViewRequest(
            peer=bot_entity,
            bot=bot_entity,
            platform="android",
            url=BOT_URL,
            from_bot_menu=True
        ))
        parsed = urllib.parse.urlparse(web_view.url)
        params = urllib.parse.parse_qs(parsed.fragment)
        raw_init_data = params.get("tgWebAppData", [None])[0]
        if not raw_init_data and "query_id=" in parsed.fragment:
            raw_init_data = parsed.fragment
        return raw_init_data
    except Exception as e:
        log(f"Gagal mengambil WebApp initData: {e}", "ERROR", phone)
        return None


# ======================== CLAIM ENGINE ========================
class TreasureClaimer:
    def __init__(self, phone, init_data, user_id):
        self.phone = phone
        self.init_data = init_data
        self.user_id = str(user_id)
        self.device_id = f"dev_{self.user_id[-6:]}_{random.randint(1000, 9999)}"
        self.user_agent = "Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
        self.action_tokens = {}

    def _headers(self):
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "X-Telegram-Init-Data": self.init_data,
            "X-Device-Id": self.device_id,
            "X-Prev-Uid": self.user_id,
            "Origin": BASE_URL,
            "Referer": f"{BASE_URL}/"
        }

    def request(self, endpoint, method="GET", body=None):
        url = f"{BASE_URL}{endpoint}"
        data_bytes = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data_bytes, headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                text = resp.read().decode("utf-8")
                try:
                    return json.loads(text)
                except Exception:
                    return {"ok": True, "raw": text}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8") if hasattr(e, "read") else ""
            try:
                return json.loads(err_body)
            except Exception:
                return {"ok": False, "status": e.code, "error": err_body}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def sync_user(self):
        res = self.request("/api/user", method="GET")
        if res and isinstance(res, dict) and "balance" in res:
            self.action_tokens.update(res.get("actionTokens", {}))
            return res
        return None

    def claim_collect_treasure(self, user_info):
        """Klaim Hasil Tambang / Collect TREASURE (Miner Reward)"""
        log("Mengecek klaim 'Collect TREASURE' (Mining)...", "MINE", self.phone)
        mine_ready = user_info.get("mineReady", False)
        
        if mine_ready:
            log("Status: REWARD READY! Mengirim permintaan klaim...", "MINE", self.phone)
            token = self.action_tokens.get("mine")
            body = {"actionToken": token} if token else {}
            res = self.request("/api/collect", method="POST", body=body)
            if res.get("reward") or res.get("balance"):
                reward = res.get("reward", 80)
                new_bal = res.get("balance")
                log(f"BERHASIL COLLECT TREASURE! +{reward} Coins. Saldo: {new_bal}", "SUCCESS", self.phone)
                if "newActionToken" in res:
                    self.action_tokens["mine"] = res["newActionToken"]
            else:
                log(f"Gagal klaim mining: {res}", "WARN", self.phone)
        else:
            last_collected = user_info.get("lastMineCollectedAt") or 0
            interval_ms = user_info.get("mineIntervalMs") or 7200000
            now_ms = int(time.time() * 1000)
            elapsed = now_ms - last_collected
            remaining_sec = max(0, int((interval_ms - elapsed) / 1000))
            mins, secs = divmod(remaining_sec, 60)
            hrs, mins = divmod(mins, 60)
            log(f"Mining masih berjalan. Waktu klaim berikutnya: {hrs:02d} jam {mins:02d} menit lagi.", "INFO", self.phone)

    def claim_daily(self):
        log("Mengecek Daily Streak Check-in...", "DAILY", self.phone)
        token = self.action_tokens.get("checkin")
        res = self.request("/api/checkin", method="POST", body={"actionToken": token} if token else {})
        if res.get("reward"):
            log(f"Daily Check-in Sukses! +{res.get('reward')} Coins. Saldo: {res.get('balance')}", "SUCCESS", self.phone)

    def claim_tasks(self):
        log("Mengecek tugas (tasks)...", "TASKS", self.phone)
        tasks_res = self.request("/api/tasks", method="GET")
        uncompleted = [t for t in tasks_res.get("tasks", []) if not t.get("isCompleted")]
        token = self.action_tokens.get("complete_task")
        for t in uncompleted:
            b = {"action": "claim", "taskId": t["id"]}
            if token:
                b["actionToken"] = token
            r = self.request("/api/tasks", method="POST", body=b)
            if r.get("ok"):
                log(f"Klaim Task [{t.get('title')}] Sukses!", "SUCCESS", self.phone)
                if "newActionToken" in r:
                    token = r["newActionToken"]
                    self.action_tokens["complete_task"] = token
            time.sleep(1.2)

    def claim_ads(self):
        log("Mengecek Watch Ads...", "ADS", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        rem_ads = ads_info.get("ads", {}).get("remainingToday", 0) if ads_info.get("ok") else 0
        while rem_ads > 0:
            time.sleep(random.uniform(2.5, 3.5))
            r = self.request("/api/ads", method="POST", body={"action": "watch_ad", "watchDurationMs": 15000})
            if r.get("ok"):
                rem_ads = r.get("remainingToday", rem_ads - 1)
                log(f"Watch Ad Sukses! Saldo: {r.get('newBalance')}. Sisa: {rem_ads}", "SUCCESS", self.phone)
            else:
                break

    def claim_ad_missions(self):
        log("Mengecek Ad Missions...", "MISSION", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        mission_cfg = ads_info.get("adMission", {}) if ads_info.get("ok") else {}
        rem_missions = mission_cfg.get("remaining", 0)
        m_id = mission_cfg.get("completed", 0) + 1
        while rem_missions > 0:
            time.sleep(random.uniform(2.0, 3.5))
            r = self.request("/api/ads", method="POST", body={"action": "claim_ad_mission", "missionId": m_id, "missionDurationMs": 13000})
            if r.get("ok"):
                rem_missions = r.get("adMission", {}).get("remaining", rem_missions - 1)
                m_id += 1
                log(f"Misi Sponsor Sukses! Saldo: {r.get('newBalance')}. Sisa: {rem_missions}", "SUCCESS", self.phone)
            else:
                break

    def claim_spins(self):
        log("Mengecek Lucky Spin & Tiket...", "SPIN", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        spin_token = self.action_tokens.get("spin_watch_ad")
        rem_spins = ads_info.get("spin", {}).get("remainingToday", 0) if ads_info.get("ok") else 0
        while rem_spins > 0:
            time.sleep(2.5)
            b = {"action": "spin_watch_ad", "watchDurationMs": 15000}
            if spin_token:
                b["actionToken"] = spin_token
            r = self.request("/api/ads", method="POST", body=b)
            if r.get("ok"):
                rem_spins = r.get("remainingToday", rem_spins - 1)
                if "newActionToken" in r:
                    spin_token = r["newActionToken"]
                    self.action_tokens["spin_watch_ad"] = spin_token
                log(f"+1 Tiket Spin! Sisa: {rem_spins}", "SUCCESS", self.phone)
            else:
                break

        usr = self.sync_user()
        tickets = usr.get("spinTickets", 0) if usr else 0
        while tickets > 0:
            time.sleep(2)
            r = self.request("/api/ads", method="POST", body={"action": "spin"})
            if r.get("ok"):
                tickets = r.get("spinTickets", tickets - 1)
                log(f"Spin Sukses! +{r.get('reward')} Coins. Saldo: {r.get('newBalance')}", "SUCCESS", self.phone)
            else:
                break

    def execute_all(self):
        log("================== MEMULAI SIKLUS AUTOCLAIM ==================", "START", self.phone)
        user = self.sync_user()
        if not user:
            log("Gagal sync user. Mencoba lagi nanti...", "ERROR", self.phone)
            return

        log(f"User: {user.get('firstName')} | Saldo Awal: {user.get('balance')} TREASURE Coins", "INFO", self.phone)

        # 1. Collect TREASURE (Hasil Tambang / Mining)
        self.claim_collect_treasure(user)

        # 2. Daily Streak Check-in
        self.claim_daily()

        # 3. Tasks
        self.claim_tasks()

        # 4. Watch Ads (15/15)
        self.claim_ads()

        # 5. Ad Missions (25/25)
        self.claim_ad_missions()

        # 6. Lucky Spin
        self.claim_spins()

        final_u = self.sync_user()
        bal = final_u.get("balance") if final_u else user.get("balance")
        log(f"Siklus Selesai! Saldo Sekarang: {bal} TREASURE Coins.", "DONE", self.phone)
        log("==============================================================\n", "INFO", self.phone)


# ======================== RUNNER ========================
async def run_bot_for_phone(phone):
    client, me = await login_and_get_client(phone)
    if not client:
        return

    interval = CONFIG.get("loop_interval_seconds", 300)
    print("\n" + "=" * 55)
    print(f"  [+] AUTO-START AKTIF UNTUK: {phone} ({me.first_name})")
    print(f"  [+] Termasuk: COLLECT TREASURE (+80 per 2 jam)")
    print(f"  [+] Interval Pengecekan: {interval} detik")
    print("=" * 55 + "\n")

    while True:
        try:
            init_data = await fetch_init_data(client, phone)
            if init_data:
                claimer = TreasureClaimer(phone, init_data, me.id)
                claimer.execute_all()
        except Exception as e:
            log(f"Terjadi kesalahan siklus: {e}", "CRITICAL", phone)

        log(f"Menunggu {interval} detik hingga pengecekan berikutnya...")
        await asyncio.sleep(interval)

def main():
    print("""
  _____                                    _   _             _   
 |_   _| __ ___  __ _ ___ _   _ _ __ ___  | | | |_   _ _ __ | |_ 
   | || '__/ _ \/ _` / __| | | | '__/ _ \ | |_| | | | | '_ \| __|
   | || | |  __/ (_| \__ \ |_| | | |  __/ |  _  | |_| | | | | |_ 
   |_||_|  \___|\__,_|___/\__,_|_|  \___| |_| |_|\__,_|_| |_|\__|
           TELETHON AUTO-REFRESH & COLLECT TREASURE
    """)
    phone_input = input("Masukkan Nomor HP Telegram (+62xxx): ").strip()
    if not phone_input:
        print("Nomor HP tidak boleh kosong!")
        return

    try:
        asyncio.run(run_bot_for_phone(phone_input))
    except KeyboardInterrupt:
        print("\nBot dihentikan oleh pengguna.")

if __name__ == "__main__":
    main()
