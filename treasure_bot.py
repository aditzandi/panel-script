"""
================================================================================
TREASURE HUNT BOT (@treasure_hunt12_bot) - FULL AUTOCLAIM STANDALONE BOT
================================================================================
Deskripsi:
  Bot python mandiri (tanpa browser / headless browser).
  Berjalan secara otomatis untuk mengklaim semua hadiah yang tersedia:
  1. Mining TREASURE (setiap siklus cooldown)
  2. Daily Streak Check-in (+5 ~ +80 TREASURE)
  3. All Tasks (Social/Partner tasks: +10 Coins per task)
  4. Ads Reward (Tonton Iklan: +15 Coins per ad, limit 15/hari)
  5. Ad Mission (Misi Sponsor: +20 Coins per mission, limit 25/hari)
  6. Spin Watch Ad & Lucky Wheel Spin (+10 ~ ratusan Coins)
  7. Milestone Referral (Otomatis claim jika ada milestone yang tercapai)

Petunjuk Penggunaan:
  1. Siapkan file konfigurasi 'config.json' di direktori yang sama (atau isi variabel di bawah).
  2. Jalankan skrip:
       python treasure_bot.py
  3. Bot akan menjalankan satu putaran penuh klaim instan, lalu terus berjalan
     dalam mode scheduler (loop latar belakang) tanpa perlu intervensi apa pun.
================================================================================
"""

import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

# ======================== DEFAULT CONFIGURATION ========================
CONFIG_FILE = "config.json"

DEFAULT_INIT_DATA = (
    "query_id=AAF4zmsABAAAAHjOawDjFPy6&user=%7B%22id%22%3A8596999800%2C%22first_name%22%3A"
    "%22Rizka%20Cindranita%22%2C%22last_name%22%3A%22Kurnia%20Dewi%22%2C%22username%22%3A"
    "%22rizka91%22%2C%22language_code%22%3A%22id%22%2C%22allows_write_to_pm%22%3Atrue%2C"
    "%22photo_url%22%3A%22https%3A%5C%2F%5C%2Ft.me%5C%2Fi%5C%2Fuserpic%5C%2F320%5C%2F"
    "-dtvZtiqnDaJzX-Oj8u0Q0gxu52YNCDTD8mP9AXqG_MFg8vlUx9w_rdZbCrRJUnm.svg%22%7D&"
    "auth_date=1795976099&signature=BRRV2uxCGjdAhRfi_LTbrSwlouP5NaCmS-DnqH9SGE2k7whgWlSuq8ZzwY"
    "-ISCZ3UPrNh-vLmc0GjqJLAUqyAw&hash=f63173e5dbdb639786c7576831c3f59beb8ce11c6b70a524fdb0b4fb293d06a7"
)
DEFAULT_DEVICE_ID = "dev_k4g1vix02r_mx25sszj"
DEFAULT_PREV_UID = "8596999800"

BASE_URL = "https://treasuremine.fun"

def log(msg, tag="INFO"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [{tag}] {msg}")

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log(f"Gagal membaca {CONFIG_FILE}, menggunakan nilai default: {e}", "WARN")
    
    cfg = {
        "initData": DEFAULT_INIT_DATA,
        "deviceId": DEFAULT_DEVICE_ID,
        "prevUid": DEFAULT_PREV_UID,
        "loopIntervalSeconds": 300  # Cek ulang setiap 5 menit
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)
    return cfg

class TreasureHuntClient:
    def __init__(self, init_data, device_id, prev_uid):
        self.init_data = init_data
        self.device_id = device_id
        self.prev_uid = prev_uid
        self.user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
        self.action_tokens = {}

    def _headers(self):
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "X-Telegram-Init-Data": self.init_data,
            "X-Device-Id": self.device_id,
            "X-Prev-Uid": str(self.prev_uid),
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
            log(f"HTTP {e.code} pada {endpoint}: {err_body}", "ERROR")
            try:
                return json.loads(err_body)
            except Exception:
                return {"ok": False, "error": f"HTTP {e.code}"}
        except Exception as e:
            log(f"Request error pada {endpoint}: {e}", "ERROR")
            return {"ok": False, "error": str(e)}

    def sync_user(self):
        res = self.request("/api/user", method="GET")
        if res and isinstance(res, dict) and "balance" in res:
            tokens = res.get("actionTokens", {})
            self.action_tokens.update(tokens)
            return res
        return None

    def claim_daily(self):
        log("Mengecek klaim Daily Streak...", "DAILY")
        token = self.action_tokens.get("checkin")
        body = {"actionToken": token} if token else {}
        res = self.request("/api/checkin", method="POST", body=body)
        if res.get("reward") or res.get("ok"):
            log(f"Berhasil claim Daily Check-in! +{res.get('reward', 0)} TREASURE. Saldo: {res.get('balance')}", "SUCCESS")
            if "newActionToken" in res:
                self.action_tokens["checkin"] = res["newActionToken"]
        else:
            log("Daily Check-in belum siap atau sudah diklaim hari ini.", "INFO")

    def claim_mining(self):
        log("Mengecek klaim Mining...", "MINE")
        token = self.action_tokens.get("mine")
        body = {"actionToken": token} if token else {}
        res = self.request("/api/collect", method="POST", body=body)
        if res.get("reward") or res.get("ok"):
            log(f"Berhasil claim Hasil Mining! +{res.get('reward', 0)} TREASURE. Saldo: {res.get('balance')}", "SUCCESS")
            if "newActionToken" in res:
                self.action_tokens["mine"] = res["newActionToken"]
        else:
            log("Mining masih berjalan / belum mencapai waktu klaim.", "INFO")

    def claim_tasks(self):
        log("Mengecek tugas sosial / partner...", "TASKS")
        tasks_res = self.request("/api/tasks", method="GET")
        tasks = tasks_res.get("tasks", []) if isinstance(tasks_res, dict) else []
        uncompleted = [t for t in tasks if not t.get("isCompleted")]
        log(f"Ditemukan {len(uncompleted)} tugas yang belum selesai.", "TASKS")
        
        token = self.action_tokens.get("complete_task")
        for t in uncompleted:
            task_id = t.get("id")
            title = t.get("title")
            reward = t.get("reward", 10)
            log(f"Mengklaim task: [{title}] (+{reward})...", "TASKS")
            body = {
                "action": "claim",
                "taskId": task_id
            }
            if token:
                body["actionToken"] = token
            
            res = self.request("/api/tasks", method="POST", body=body)
            if res.get("ok") or res.get("newBalance"):
                log(f"Sukses klaim task [{title}]! Saldo baru: {res.get('newBalance')}", "SUCCESS")
                if "newActionToken" in res:
                    token = res["newActionToken"]
                    self.action_tokens["complete_task"] = token
            else:
                log(f"Gagal klaim task [{title}]: {res}", "WARN")
            time.sleep(1.5)

    def claim_ads(self):
        log("Mengecek kuota Tonton Iklan (Watch Ad)...", "ADS")
        ads_info = self.request("/api/ads", method="GET")
        if not ads_info.get("ok"):
            return

        ads_cfg = ads_info.get("ads", {})
        remaining = ads_cfg.get("remainingToday", 0)
        log(f"Sisa tonton iklan hari ini: {remaining}/{ads_cfg.get('maxAds', 15)}", "ADS")

        while remaining > 0:
            log(f"Menjalankan Watch Ad (sisa: {remaining}). Menunggu 3 detik simulasi...", "ADS")
            time.sleep(random.uniform(2.5, 4.0))
            payload = {
                "action": "watch_ad",
                "watchDurationMs": random.randint(15000, 20000)
            }
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                remaining = res.get("remainingToday", remaining - 1)
                log(f"Sukses tonton iklan! +{res.get('totalReward', 15)} Coins. Saldo: {res.get('newBalance')}. Sisa: {remaining}", "SUCCESS")
            else:
                log(f"Gagal klaim iklan: {res}", "WARN")
                break
            time.sleep(1.0)

    def claim_ad_missions(self):
        log("Mengecek kuota Misi Iklan Sponsor (Ad Missions)...", "MISSION")
        ads_info = self.request("/api/ads", method="GET")
        if not ads_info.get("ok"):
            return

        mission_cfg = ads_info.get("adMission", {})
        remaining = mission_cfg.get("remaining", 0)
        log(f"Sisa misi sponsor hari ini: {remaining}/{mission_cfg.get('max', 25)}", "MISSION")

        mission_id = mission_cfg.get("completed", 0) + 1
        while remaining > 0:
            log(f"Menjalankan Misi Sponsor #{mission_id} (sisa: {remaining})...", "MISSION")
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
                log(f"Sukses klaim misi sponsor! +{res.get('reward', 20)} Coins. Saldo: {res.get('newBalance')}. Sisa: {remaining}", "SUCCESS")
            else:
                log(f"Gagal klaim misi sponsor: {res}", "WARN")
                break
            time.sleep(1.0)

    def claim_spins(self):
        log("Mengecek tiket & hadiah Lucky Spin...", "SPIN")
        ads_info = self.request("/api/ads", method="GET")
        spin_cfg = ads_info.get("spin", {}) if ads_info.get("ok") else {}
        remaining_spin_ads = spin_cfg.get("remainingToday", 0)

        # 1. Tonton iklan spin untuk mendapatkan tiket
        spin_token = self.action_tokens.get("spin_watch_ad")
        while remaining_spin_ads > 0:
            log(f"Mengklaim tiket spin dari iklan (sisa: {remaining_spin_ads})...", "SPIN")
            time.sleep(random.uniform(2.0, 3.5))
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
                log(f"Sukses mendapatkan 1 Tiket Spin! Total tiket: {res.get('spinTickets')}. Sisa kuota: {remaining_spin_ads}", "SUCCESS")
            else:
                log(f"Gagal mendapatkan tiket spin: {res}", "WARN")
                break
            time.sleep(1.0)

        # 2. Putar Spin dengan semua tiket yang dimiliki
        # Cek jumlah tiket terbaru
        usr = self.sync_user()
        tickets = usr.get("spinTickets", 0) if usr else 0
        log(f"Memiliki {tickets} Tiket Spin yang siap diputar.", "SPIN")

        while tickets > 0:
            log(f"Memutar Roda Keberuntungan (Spin)...", "SPIN")
            time.sleep(2.0)
            payload = {"action": "spin"}
            res = self.request("/api/ads", method="POST", body=payload)
            if res.get("ok"):
                tickets = res.get("spinTickets", tickets - 1)
                log(f"Hasil Spin: +{res.get('reward')} Coins! Saldo baru: {res.get('newBalance')}. Sisa tiket: {tickets}", "SUCCESS")
            else:
                log(f"Gagal spin: {res}", "WARN")
                break
            time.sleep(1.0)

    def run_cycle(self):
        log("================== MEMULAI SIKLUS AUTOCLAIM ==================", "START")
        user = self.sync_user()
        if not user:
            log("Gagal menyinkronkan user. Periksa kembali initData / koneksi internet.", "ERROR")
            return

        log(f"User: {user.get('firstName')} (@{user.get('username')}) | Level: {user.get('level')} ({user.get('minerLevelName')})", "INFO")
        log(f"Saldo Awal: {user.get('balance')} TREASURE Coins", "BALANCE")

        # 1. Daily Check-in
        self.claim_daily()

        # 2. Mining Reward
        self.claim_mining()

        # 3. Social / Partner Tasks
        self.claim_tasks()

        # 4. Watch Ads (+15 per ad)
        self.claim_ads()

        # 5. Ad Missions (+20 per mission)
        self.claim_ad_missions()

        # 6. Spin Tickets & Lucky Spin
        self.claim_spins()

        # Final Sync
        final_user = self.sync_user()
        final_balance = final_user.get("balance") if final_user else user.get("balance")
        log(f"Siklus selesai! Saldo Akhir Saat Ini: {final_balance} TREASURE Coins.", "DONE")
        log("==============================================================\n")

def main():
    print("""
  _____                                    _   _             _   
 |_   _| __ ___  __ _ ___ _   _ _ __ ___  | | | |_   _ _ __ | |_ 
   | || '__/ _ \/ _` / __| | | | '__/ _ \ | |_| | | | | '_ \| __|
   | || | |  __/ (_| \__ \ |_| | | |  __/ |  _  | |_| | | | | |_ 
   |_||_|  \___|\__,_|___/\__,_|_|  \___| |_| |_|\__,_|_| |_|\__|
                      Autonomous Claim Bot
    """)
    cfg = load_config()
    client = TreasureHuntClient(
        init_data=cfg["initData"],
        device_id=cfg.get("deviceId", DEFAULT_DEVICE_ID),
        prev_uid=cfg.get("prevUid", DEFAULT_PREV_UID)
    )

    interval = cfg.get("loopIntervalSeconds", 300)
    log(f"Bot aktif dalam mode daemon / loop otomatis. Interval per siklus: {interval} detik.")

    while True:
        try:
            client.run_cycle()
        except KeyboardInterrupt:
            log("Bot dihentikan oleh pengguna.", "STOP")
            break
        except Exception as e:
            log(f"Terjadi error tak terduga pada siklus: {e}", "CRITICAL")

        log(f"Menunggu {interval} detik hingga siklus pemeriksaan berikutnya...")
        time.sleep(interval)

if __name__ == "__main__":
    main()
