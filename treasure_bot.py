"""
================================================================================
TREASURE HUNT BOT (@treasure_hunt12_bot) - TELETHON SINGLE/MULTI LOGIN & AUTO-START
================================================================================
Alur Sederhana:
  1. Input Nomor HP (+62xxx).
  2. Jika nomor sudah pernah login -> Langsung Auto-Start!
  3. Jika nomor baru -> Masukkan OTP (dan 2FA jika ada) -> Langsung Auto-Start!
  4. Auto Refresh WebApp initData via Telethon setiap kali siklus berjalan.
  5. Berjalan looping mandiri di latar belakang tanpa henti.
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

# ======================== KONFIGURASI ========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SESSIONS_DIR = os.path.join(BASE_DIR, "sessions")
os.makedirs(SESSIONS_DIR, exist_ok=True)

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DEFAULT_CONFIG = {
    "api_id": 38677940,
    "api_hash": "a9a854cf64e92ccb34512a95cdd35279",
    "bot_username": "treasure_hunt12_bot",
    "web_app_url": "https://treasuremine.fun/?v=1",
    "loop_interval_seconds": 600,  # 10 menit per siklus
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


# ======================== TELETHON AUTH & INITDATA ========================
async def login_and_get_client(phone):
    """Menangani autentikasi Telethon nomor HP dan mengembalikan client yang terverifikasi"""
    if not phone.startswith("+"):
        phone = "+" + phone

    session_path = os.path.join(SESSIONS_DIR, phone)
    client = TelegramClient(session_path, API_ID, API_HASH)
    await client.connect()

    if await client.is_user_authorized():
        me = await client.get_me()
        log(f"Akun sudah aktif: {me.first_name} (ID: {me.id})", "AUTH", phone)
        return client, me

    print(f"\n[>] Mengirim kode OTP ke nomor {phone}...")
    try:
        await client.send_code_request(phone)
    except PhoneNumberInvalidError:
        print("[-] Nomor telepon tidak valid!")
        await client.disconnect()
        return None, None
    except FloodWaitError as e:
        print(f"[-] Terkena FloodWait Telegram. Silakan tunggu {e.seconds} detik.")
        await client.disconnect()
        return None, None
    except Exception as e:
        print(f"[-] Gagal mengirim permintaan kode: {e}")
        await client.disconnect()
        return None, None

    code = input(f"[?] Masukkan kode OTP Telegram yang masuk ke {phone}: ").strip()
    try:
        await client.sign_in(phone, code)
    except SessionPasswordNeededError:
        pwd = input("[?] Akun mengaktifkan 2FA Password. Masukkan password Anda: ").strip()
        try:
            await client.sign_in(password=pwd)
        except Exception as e:
            print(f"[-] Password 2FA salah / gagal: {e}")
            await client.disconnect()
            return None, None
    except Exception as e:
        print(f"[-] Gagal login OTP: {e}")
        await client.disconnect()
        return None, None

    me = await client.get_me()
    print(f"\n[+] Login Berhasil! Selamat datang, {me.first_name} (ID: {me.id})")
    return client, me

async def fetch_init_data(client, phone):
    """Mengambil query_id WebApp fresh setiap siklus agar token tidak pernah expired"""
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
        fragment = parsed.fragment
        params = urllib.parse.parse_qs(fragment)
        raw_init_data = params.get("tgWebAppData", [None])[0]
        
        if not raw_init_data and "query_id=" in fragment:
            raw_init_data = fragment

        return raw_init_data
    except Exception as e:
        log(f"Gagal mengambil WebApp initData: {e}", "ERROR", phone)
        return None


# ======================== GAME CLAIM ENGINE ========================
class TreasureClaimer:
    def __init__(self, phone, init_data, user_id):
        self.phone = phone
        self.init_data = init_data
        self.user_id = str(user_id)
        self.device_id = f"dev_{self.user_id[-6:]}_{random.randint(1000, 9999)}"
        self.user_agent = (
            "Mozilla/5.0 (Linux; Android 13; SM-G981B) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
        )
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
                except json.JSONDecodeError:
                    return {"ok": True, "raw": text}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8") if hasattr(e, "read") else ""
            try:
                return json.loads(err_body)
            except Exception:
                return {"ok": False, "status": e.code, "error": err_body}
        except Exception as e:
            log(f"Request error pada {endpoint}: {e}", "ERROR", self.phone)
            return {"ok": False, "error": str(e)}

    def sync_user(self):
        res = self.request("/api/user", method="GET")
        if res and isinstance(res, dict) and "balance" in res:
            tokens = res.get("actionTokens", {})
            self.action_tokens.update(tokens)
            return res
        return None

    def claim_daily(self):
        log("Mengecek klaim Daily Streak...", "DAILY", self.phone)
        token = self.action_tokens.get("checkin")
        body = {"actionToken": token} if token else {}
        res = self.request("/api/checkin", method="POST", body=body)
        if res.get("reward") or res.get("ok"):
            log(f"Sukses Daily Check-in! +{res.get('reward', 0)} TREASURE. Saldo: {res.get('balance')}", "SUCCESS", self.phone)
            if "newActionToken" in res:
                self.action_tokens["checkin"] = res["newActionToken"]
        else:
            log("Daily Check-in belum siap atau sudah diklaim hari ini.", "INFO", self.phone)

    def claim_mining(self):
        log("Mengecek klaim Mining...", "MINE", self.phone)
        token = self.action_tokens.get("mine")
        body = {"actionToken": token} if token else {}
        res = self.request("/api/collect", method="POST", body=body)
        if res.get("reward") or res.get("ok"):
            log(f"Sukses Klaim Mining! +{res.get('reward', 0)} TREASURE. Saldo: {res.get('balance')}", "SUCCESS", self.phone)
            if "newActionToken" in res:
                self.action_tokens["mine"] = res["newActionToken"]
        else:
            log("Mining masih berjalan / belum mencapai waktu klaim (siklus 2 jam).", "INFO", self.phone)

    def claim_tasks(self):
        log("Mengecek tugas sosial / partner...", "TASKS", self.phone)
        tasks_res = self.request("/api/tasks", method="GET")
        tasks = tasks_res.get("tasks", []) if isinstance(tasks_res, dict) else []
        uncompleted = [t for t in tasks if not t.get("isCompleted")]
        log(f"Ditemukan {len(uncompleted)} tugas yang belum selesai.", "TASKS", self.phone)
        
        token = self.action_tokens.get("complete_task")
        for t in uncompleted:
            task_id = t.get("id")
            title = t.get("title")
            reward = t.get("reward", 10)
            body = {"action": "claim", "taskId": task_id}
            if token:
                body["actionToken"] = token
            
            res = self.request("/api/tasks", method="POST", body=body)
            if res.get("ok") or res.get("newBalance"):
                log(f"Sukses klaim task [{title}]! Saldo baru: {res.get('newBalance')}", "SUCCESS", self.phone)
                if "newActionToken" in res:
                    token = res["newActionToken"]
                    self.action_tokens["complete_task"] = token
            time.sleep(1.2)

    def claim_ads(self):
        log("Mengecek kuota Watch Ads...", "ADS", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        if not ads_info.get("ok"):
            return

        ads_cfg = ads_info.get("ads", {})
        remaining = ads_cfg.get("remainingToday", 0)
        log(f"Sisa tonton iklan hari ini: {remaining}/{ads_cfg.get('maxAds', 15)}", "ADS", self.phone)

        while remaining > 0:
            time.sleep(random.uniform(2.5, 3.5))
            payload = {
                "action": "watch_ad",
                "watchDurationMs": random.randint(15000, 20000)
            }
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                remaining = res.get("remainingToday", remaining - 1)
                log(f"Tonton Iklan +{res.get('totalReward', 15)} Coins. Saldo: {res.get('newBalance')}. Sisa: {remaining}", "SUCCESS", self.phone)
            else:
                break
            time.sleep(1.0)

    def claim_ad_missions(self):
        log("Mengecek kuota Misi Iklan Sponsor...", "MISSION", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        if not ads_info.get("ok"):
            return

        mission_cfg = ads_info.get("adMission", {})
        remaining = mission_cfg.get("remaining", 0)
        log(f"Sisa misi sponsor hari ini: {remaining}/{mission_cfg.get('max', 25)}", "MISSION", self.phone)

        mission_id = mission_cfg.get("completed", 0) + 1
        while remaining > 0:
            time.sleep(random.uniform(2.0, 3.5))
            payload = {
                "action": "claim_ad_mission",
                "missionId": mission_id,
                "missionDurationMs": random.randint(12000, 16000)
            }
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                remaining = res.get("adMission", {}).get("remaining", remaining - 1)
                mission_id += 1
                log(f"Misi Sponsor +{res.get('reward', 20)} Coins. Saldo: {res.get('newBalance')}. Sisa: {remaining}", "SUCCESS", self.phone)
            else:
                break
            time.sleep(1.0)

    def claim_spins(self):
        log("Mengecek tiket & hadiah Lucky Spin...", "SPIN", self.phone)
        ads_info = self.request("/api/ads", method="GET")
        spin_cfg = ads_info.get("spin", {}) if ads_info.get("ok") else {}
        remaining_spin_ads = spin_cfg.get("remainingToday", 0)

        spin_token = self.action_tokens.get("spin_watch_ad")
        while remaining_spin_ads > 0:
            time.sleep(random.uniform(2.0, 3.0))
            payload = {
                "action": "spin_watch_ad",
                "watchDurationMs": random.randint(15000, 18000)
            }
            if spin_token:
                payload["actionToken"] = spin_token
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                remaining_spin_ads = res.get("remainingToday", remaining_spin_ads - 1)
                if "newActionToken" in res:
                    spin_token = res["newActionToken"]
                    self.action_tokens["spin_watch_ad"] = spin_token
                log(f"+1 Tiket Spin! Total: {res.get('spinTickets')}. Sisa kuota: {remaining_spin_ads}", "SUCCESS", self.phone)
            else:
                break
            time.sleep(1.0)

        usr = self.sync_user()
        tickets = usr.get("spinTickets", 0) if usr else 0
        while tickets > 0:
            time.sleep(2.0)
            payload = {"action": "spin"}
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                tickets = res.get("spinTickets", tickets - 1)
                log(f"Hasil Spin: +{res.get('reward')} Coins! Saldo: {res.get('newBalance')}. Sisa tiket: {tickets}", "SUCCESS", self.phone)
            else:
                break
            time.sleep(1.0)

    def execute_all(self):
        log("=== MEMULAI SIKLUS CLAIM ===", "START", self.phone)
        user = self.sync_user()
        if not user:
            log("Gagal menyinkronkan data user. Periksa koneksi/initData.", "ERROR", self.phone)
            return

        log(f"User: {user.get('firstName')} | Saldo Awal: {user.get('balance')} TREASURE Coins", "INFO", self.phone)
        
        self.claim_daily()
        self.claim_mining()
        self.claim_tasks()
        self.claim_ads()
        self.claim_ad_missions()
        self.claim_spins()

        final_user = self.sync_user()
        final_balance = final_user.get("balance") if final_user else user.get("balance")
        log(f"Siklus selesai! Saldo Sekarang: {final_balance} TREASURE Coins.", "DONE", self.phone)
        log("===================================\n", "INFO", self.phone)


# ======================== MAIN WORKFLOW ========================
async def run_bot_for_phone(phone):
    client, me = await login_and_get_client(phone)
    if not client:
        return

    interval = CONFIG.get("loop_interval_seconds", 600)
    print("\n" + "=" * 55)
    print(f"  [+] AUTO-START AKTIF UNTUK: {phone} ({me.first_name})")
    print(f"  [+] Auto Refresh InitData: AKTIF via Telethon")
    print(f"  [+] Interval Pemeriksaan Ulang: {interval} detik")
    print("  [+] Tekan Ctrl+C untuk berhenti kapan saja")
    print("=" * 55 + "\n")

    while True:
        try:
            log("Meminta WebApp initData terbaru dari Telegram...", "AUTH", phone)
            init_data = await fetch_init_data(client, phone)
            if init_data:
                claimer = TreasureClaimer(phone=phone, init_data=init_data, user_id=me.id)
                claimer.execute_all()
            else:
                log("Gagal mendapatkan initData pada siklus ini. Mencoba lagi nanti...", "WARN", phone)
        except Exception as e:
            log(f"Terjadi kesalahan siklus: {e}", "CRITICAL", phone)

        log(f"Istirahat {interval} detik hingga jadwal klaim berikutnya...")
        await asyncio.sleep(interval)

def main():
    print("""
  _____                                    _   _             _   
 |_   _| __ ___  __ _ ___ _   _ _ __ ___  | | | |_   _ _ __ | |_ 
   | || '__/ _ \/ _` / __| | | | '__/ _ \ | |_| | | | | '_ \| __|
   | || | |  __/ (_| \__ \ |_| | | |  __/ |  _  | |_| | | | | |_ 
   |_||_|  \___|\__,_|___/\__,_|_|  \___| |_| |_|\__,_|_| |_|\__|
           TELETHON AUTO-REFRESH & AUTOCLAIM PANEL
    """)
    phone_input = input("Masukkan Nomor HP Telegram Anda (contoh: +628123456789): ").strip()
    if not phone_input:
        print("Nomor HP tidak boleh kosong!")
        return

    try:
        asyncio.run(run_bot_for_phone(phone_input))
    except KeyboardInterrupt:
        print("\n[!] Bot dihentikan oleh pengguna. Sampai jumpa!")

if __name__ == "__main__":
    main()
