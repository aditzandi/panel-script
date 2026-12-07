import json
import re
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
import requests

BASE_URL = "https://trewards-frontend.onrender.com"
CONFIG_PATH = Path(__file__).parent / "config.json"

AD_BLOCKS = [
    ("adCounter1", "Watch & Earn (+10,000 TR)", 20),
    ("adCounter2", "Bonus Ad (+10,000 TR)", 20),
    ("adCounter3", "TON Bonus x3 (+0.0005 TON)", 50),
    ("adCounter4", "TON Bonus x4 (+0.0005 TON)", 50),
]


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_user_from_init_data(init_data: str) -> dict:
    parsed = urllib.parse.parse_qs(init_data)
    user_raw = parsed.get("user", ["{}"])[0]
    return json.loads(user_raw)


def ts_ms() -> int:
    return int(time.time() * 1000)


def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class TRewardsBot:
    def __init__(self, init_data: str, delay_seconds: float = 1.5):
        self.init_data = init_data
        self.delay = delay_seconds
        self.user_info = parse_user_from_init_data(init_data)
        self.user_id = self.user_info.get("id")
        if not self.user_id:
            raise ValueError("user_id tidak ditemukan di dalam init_data.")

        self.session = requests.Session()
        self.session.headers.update({
            "x-telegram-init-data": self.init_data,
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/158.0.0.0 Safari/537.36"
            ),
            "content-type": "application/json",
            "origin": BASE_URL,
            "referer": f"{BASE_URL}/?v=2",
        })

    def sync_user(self) -> dict:
        payload = {
            "telegram_id": self.user_id,
            "username": self.user_info.get("username", ""),
            "first_name": self.user_info.get("first_name", ""),
            "last_name": self.user_info.get("last_name", ""),
            "referrer_id": None,
            "platform": "weba",
            "webdriver_detected": False,
            "is_app_entry": True,
        }
        resp = self.session.post(
            f"{BASE_URL}/api/user/sync?_t={ts_ms()}",
            json=payload,
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            raise RuntimeError(f"Sync gagal: {data}")
        return data

    def get_tasks(self) -> list[dict]:
        resp = self.session.get(
            f"{BASE_URL}/api/tasks?user_id={self.user_id}&_t={ts_ms()}",
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("success"):
            raise RuntimeError(f"Gagal mengambil tasks: {data}")
        return data.get("tasks", [])

    def complete_task(self, task_id: str) -> dict:
        resp = self.session.post(
            f"{BASE_URL}/api/task/complete?_t={ts_ms()}",
            json={"user_id": self.user_id, "task_id": task_id},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()

    def ad_start(self, ad_block_id: str) -> dict:
        resp = self.session.post(
            f"{BASE_URL}/api/ad/start?_t={ts_ms()}",
            json={"user_id": self.user_id, "ad_block_id": ad_block_id},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()

    def ad_watch(self, payload: dict) -> dict:
        resp = self.session.post(
            f"{BASE_URL}/api/ad/watch?_t={ts_ms()}",
            json=payload,
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()

    def spin(self) -> dict:
        resp = self.session.post(
            f"{BASE_URL}/api/spin?_t={ts_ms()}",
            json={"user_id": self.user_id},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()

    def get_exclusive_tasks(self) -> list[dict]:
        resp = self.session.get(f"{BASE_URL}/?v=2", timeout=20)
        resp.raise_for_status()
        matches = re.findall(
            r"\{\s*id:\s*'(excl_[^']+)'[^}]*title:\s*'([^']+)'",
            resp.text,
        )
        return [{"id": tid, "title": title} for tid, title in matches]

    def claim_all_tasks(self) -> int:
        print("\n=== [0] CLAIM TASKS ===")
        tasks = self.get_tasks()
        pending = [t for t in tasks if t.get("active") and not t.get("completed")]
        excl_tasks = self.get_exclusive_tasks()
        all_pending = pending + excl_tasks
        print(f"Total tasks API: {len(tasks)} (belum: {len(pending)}) | Exclusive tasks: {len(excl_tasks)}")

        claimed_count = 0
        for task in all_pending:
            tid = task["id"]
            title = task.get("title", tid)
            try:
                res = self.complete_task(tid)
                if res.get("success"):
                    r_tr = res.get("reward_tr", 0)
                    r_spins = res.get("reward_spins", 0)
                    print(f"  [OK] {title} -> +{r_tr} TR, +{r_spins} Spin")
                    claimed_count += 1
                else:
                    print(f"  [SKIP] {title} -> {res.get('message', res)}")
            except requests.HTTPError as e:
                print(f"  [ERR] {title} -> {e.response.status_code}: {e.response.text}")
            except requests.RequestException as e:
                print(f"  [NET] {title} -> koneksi terputus ({e})")
            except Exception as e:
                print(f"  [ERR] {title} -> {e}")
            time.sleep(self.delay)

        return claimed_count

    def claim_all_earn(self, today_ads: dict) -> int:
        print("\n=== [1] CLAIM EARN (WATCH ADS) ===")
        total_watched = 0

        for block_id, label, daily_limit in AD_BLOCKS:
            done_today = today_ads.get(block_id, 0)
            remaining = daily_limit - done_today
            print(f"\n> {label} [{block_id}]: {done_today}/{daily_limit} (sisa {max(0, remaining)})")

            while done_today < daily_limit:
                try:
                    start_res = self.ad_start(block_id)
                    if not start_res.get("success"):
                        print(f"  [STOP] {block_id} start gagal: {start_res}")
                        break

                    ad_token = start_res["ad_token"]
                    ad_started_at = start_res.get("ad_started_at", iso_now())
                    started_at_ms = start_res.get("started_at_ms", ts_ms())

                    wait_sec = 22
                    print(f"  [WATCH] Menunggu {wait_sec} detik untuk {block_id} ({done_today + 1}/{daily_limit})...")
                    time.sleep(wait_sec)

                    now_ms = ts_ms()
                    interval_ms = max(22000, now_ms - started_at_ms)
                    watch_payload = {
                        "user_id": self.user_id,
                        "ad_block_id": block_id,
                        "ad_token": ad_token,
                        "ad_started_at": ad_started_at,
                        "verify_tapped_at": iso_now(),
                        "interval_ms": interval_ms,
                        "interval_seconds": round(interval_ms / 1000, 2),
                        "duration_sec": wait_sec,
                        "client_timestamp": started_at_ms,
                    }

                    watch_res = self.ad_watch(watch_payload)
                    if watch_res.get("success"):
                        reward = watch_res.get("reward_amount", 0)
                        currency = watch_res.get("currency", "")
                        done_today = watch_res.get("today_ads_watched", {}).get(block_id, done_today + 1)
                        total_watched += 1
                        print(f"  [OK] +{reward} {currency} ({done_today}/{daily_limit})")
                    else:
                        print(f"  [STOP] {block_id} gagal: {watch_res}")
                        break

                except requests.HTTPError as e:
                    print(f"  [ERR] HTTP {e.response.status_code}: {e.response.text}")
                    break
                except requests.RequestException as e:
                    print(f"  [NET] Koneksi terputus ({e}), mencoba lagi dalam 5 detik...")
                    time.sleep(5)
                    continue
                except Exception as e:
                    print(f"  [ERR] {e}")
                    break

                time.sleep(self.delay)

        return total_watched

    def claim_all_spin(self, spins_available: int) -> int:
        print("\n=== [2] CLAIM SPIN ===")
        print(f"Spin tersedia: {spins_available}")
        spun = 0
        remaining = spins_available

        while remaining > 0:
            try:
                res = self.spin()
                if not res.get("success"):
                    print(f"  [STOP] Spin gagal: {res}")
                    break
                prize = res.get("prize", {})
                label = prize.get("label", f"{prize.get('amount')} {prize.get('type')}")
                user = res.get("user", {})
                remaining = user.get("spins_available", remaining - 1)
                spun += 1
                print(f"  [SPIN #{spun}] Dapat: {label} | Sisa spin: {remaining}")
            except requests.HTTPError as e:
                if e.response.status_code == 429:
                    print("  [WAIT] Wheel masih berputar (429), menunggu 5 detik...")
                    time.sleep(5)
                    continue
                print(f"  [ERR] Spin HTTP {e.response.status_code}: {e.response.text}")
                break
            except requests.RequestException as e:
                print(f"  [NET] Koneksi terputus ({e}), mencoba lagi dalam 5 detik...")
                time.sleep(5)
                continue
            except Exception as e:
                print(f"  [ERR] Spin error: {e}")
                break
            time.sleep(max(self.delay, 5.5))

        return spun

    def run(self):
        print(f"Memulai bot untuk user_id={self.user_id} (@{self.user_info.get('username', '-')})")
        sync_data = self.sync_user()
        user = sync_data["user"]
        today_ads = sync_data.get("today_ads_watched", user.get("today_ads_watched", {}))
        print(
            f"Status awal -> TR: {user.get('tr_balance', 0)} | "
            f"TON: {user.get('ton_balance', 0)} | "
            f"Spins: {user.get('spins_available', 0)}"
        )

        self.claim_all_tasks()
        self.claim_all_earn(today_ads)

        sync_data = self.sync_user()
        user = sync_data["user"]
        spins = user.get("spins_available", 0)
        if spins > 0:
            self.claim_all_spin(spins)
        else:
            print("\n=== [2] CLAIM SPIN ===")
            print("Tidak ada spin tersedia.")

        final_user = self.sync_user()["user"]
        print("\n=== SELESAI ===")
        print(
            f"Status akhir -> TR: {final_user.get('tr_balance', 0)} | "
            f"TON: {final_user.get('ton_balance', 0)} | "
            f"Spins: {final_user.get('spins_available', 0)}"
        )


def save_config(cfg: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def main_menu():
    print("=" * 45)
    print("        TRewards Bot - Panel Menu")
    print("=" * 45)

    cfg = load_config() if CONFIG_PATH.exists() else {"init_data": "", "delay_seconds": 1.5}
    saved_init = cfg.get("init_data", "").strip()

    if saved_init:
        try:
            u = parse_user_from_init_data(saved_init)
            print(f"Akun tersimpan: {u.get('id')} (@{u.get('username', '-')})")
        except Exception:
            print("Akun tersimpan ditemukan di config.json")
        new_init = input("\nMasukkan initData baru (atau tekan ENTER pakai yang tersimpan): ").strip()
    else:
        new_init = input("\nMasukkan initData Telegram: ").strip()

    if new_init:
        cfg["init_data"] = new_init
        save_config(cfg)
        print("initData disimpan ke config.json.")
    elif not saved_init:
        print("initData kosong. Keluar.")
        return

    input("\nTekan ENTER untuk Start Bot...")
    bot = TRewardsBot(
        init_data=cfg["init_data"],
        delay_seconds=cfg.get("delay_seconds", 1.5),
    )
    bot.run()


if __name__ == "__main__":
    main_menu()
