import re
import os
import sys
import json
import time
import base64
import urllib.parse
from datetime import datetime
import asyncio
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
except ImportError:
    class Fore:
        GREEN = RED = YELLOW = CYAN = MAGENTA = BLUE = WHITE = RESET = ""
    class Style:
        BRIGHT = RESET_ALL = ""

try:
    from telethon import TelegramClient
    from telethon.tl.functions.messages import RequestAppWebViewRequest
    from telethon.tl.types import InputBotAppShortName
    HAS_TELETHON = True
except ImportError:
    HAS_TELETHON = False

API_BASE = "https://178-83-121-23.sslip.io/api"
BOT_USERNAME = "TonEdge_play_bot"
BOT_SHORT_NAME = "playearn"

# Default API credentials (Android/official)
DEFAULT_API_ID = 2040
DEFAULT_API_HASH = "b18441a1ff607e10a989891a5462e627"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "active_account.json")

def log(tag, msg, color=Fore.WHITE):
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] [{tag}] {color}{msg}{Style.RESET_ALL}")

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_config(account):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(account, f, indent=2)

def parse_user_from_init_data(init_data: str):
    parsed = urllib.parse.parse_qs(init_data)
    user_str = parsed.get("user", [""])[0]
    if user_str:
        try:
            return json.loads(user_str)
        except Exception:
            pass
    return {}

def get_session_files():
    """Mencari semua file .session Telethon di folder script."""
    files = []
    for f in os.listdir(BASE_DIR):
        if f.endswith(".session") and not f.endswith(".session-journal"):
            files.append(os.path.join(BASE_DIR, f))
    return files

async def _fetch_init_data_telethon_async(session_path: str, api_id: int, api_hash: str):
    client = TelegramClient(session_path, api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        raise Exception("Sesi Telegram belum terotorisasi / expired.")
    
    bot_peer = await client.get_input_entity(BOT_USERNAME)
    app = InputBotAppShortName(bot_id=bot_peer, short_name=BOT_SHORT_NAME)
    res = await client(RequestAppWebViewRequest(peer=bot_peer, app=app, platform="android", write_allowed=True))
    
    fragment = urllib.parse.urlparse(res.url).fragment
    qs = urllib.parse.parse_qs(fragment)
    init_data = qs.get("tgWebAppData", [""])[0]
    await client.disconnect()
    
    if not init_data:
        raise Exception("Gagal mengekstrak tgWebAppData dari respon Telegram.")
    return init_data

def fetch_init_data_from_telethon(session_path: str, api_id: int = None, api_hash: str = None) -> str:
    """Mengambil initData baru secara otomatis menggunakan Telethon."""
    if not HAS_TELETHON:
        raise Exception("Library telethon belum terinstall. Install dengan: pip install telethon")
    
    cfg = load_config()
    api_id = api_id or cfg.get("api_id") or DEFAULT_API_ID
    api_hash = api_hash or cfg.get("api_hash") or DEFAULT_API_HASH
    
    try:
        api_id = int(api_id)
    except Exception:
        api_id = DEFAULT_API_ID

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        init_data = loop.run_until_complete(_fetch_init_data_telethon_async(session_path, api_id, api_hash))
        return init_data
    finally:
        loop.close()

async def _login_telethon_interactive_async(phone: str, api_id: int, api_hash: str):
    # Buat nama sesi otomatis dari nomor telepon yang bersih dari karakter non-digit
    clean_phone = re.sub(r'\D', '', phone)
    session_name = f"tele_{clean_phone}" if clean_phone else "tonedge_telethon"
    session_path = os.path.join(BASE_DIR, session_name)
    
    client = TelegramClient(session_path, api_id, api_hash)
    await client.connect()
    
    if not await client.is_user_authorized():
        sent = await client.send_code_request(phone)
        code = input("Masukkan Kode OTP dari Telegram: ").strip()
        try:
            await client.sign_in(phone, code)
        except Exception as e:
            if "Two-steps verification" in str(e) or "2FA" in str(e) or "password" in str(e).lower():
                pwd = input("Masukkan Password 2FA Akun Telegram: ").strip()
                await client.sign_in(password=pwd)
            else:
                raise e

    me = await client.get_me()
    log("TELETHON", f"Login Berhasil! Akun: {me.first_name} (@{me.username or me.id})", Fore.GREEN)
    
    bot_peer = await client.get_input_entity(BOT_USERNAME)
    app = InputBotAppShortName(bot_id=bot_peer, short_name=BOT_SHORT_NAME)
    res = await client(RequestAppWebViewRequest(peer=bot_peer, app=app, platform="android", write_allowed=True))
    
    fragment = urllib.parse.urlparse(res.url).fragment
    qs = urllib.parse.parse_qs(fragment)
    init_data = qs.get("tgWebAppData", [""])[0]
    await client.disconnect()
    
    session_file = session_name + ".session" if not session_name.endswith(".session") else session_name
    return session_file, init_data

def telethon_login_interactive():
    if not HAS_TELETHON:
        print(f"{Fore.RED}[!] Library telethon belum terinstall. Install dengan: pip install telethon{Style.RESET_ALL}")
        return None

    cfg = load_config()
    print(f"\n{Fore.CYAN}═══ LOGIN AKUN TELEGRAM VIA TELETHON ═══{Style.RESET_ALL}")
    
    phone = input("Masukkan Nomor HP Telegram (contoh: +628123456789): ").strip()
    if not phone:
        print(f"{Fore.RED}[!] Nomor HP tidak boleh kosong.{Style.RESET_ALL}")
        return None

    api_id = cfg.get("api_id", DEFAULT_API_ID)
    api_hash = cfg.get("api_hash", DEFAULT_API_HASH)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        session_file, init_data = loop.run_until_complete(_login_telethon_interactive_async(phone, api_id, api_hash))
        account = {
            "login_type": "telethon",
            "session_file": session_file,
            "api_id": api_id,
            "api_hash": api_hash,
            "init_data": init_data
        }
        save_config(account)
        log("TELETHON", f"✓ Sesi ({session_file}) dan initData berhasil disimpan!", Fore.GREEN)
        return account
    except Exception as e:
        log("TELETHON", f"Gagal login Telethon: {e}", Fore.RED)
        return None
    finally:
        loop.close()

class AdsgramEngine:
    """Mesin emulator Adsgram resmi untuk memicu event tracking S2S."""
    def __init__(self, init_data: str, telegram_id: int):
        self.init_data = init_data
        self.telegram_id = str(telegram_id)
        parsed = urllib.parse.parse_qs(init_data)
        
        items = []
        for k, v_list in parsed.items():
            if k not in ['hash', 'signature']:
                items.append(f"{k}={v_list[0]}")
        items.sort()
        b64 = base64.b64encode("\n".join(items).encode('utf-8')).decode('utf-8')
        self.data_check_string = b64.replace('+', '-').replace('/', '_').rstrip('=')
        self.signature = parsed.get('signature', [''])[0]

    def simulate_ad(self, block_id: str, is_task=False):
        try:
            platforms = [
                ('ios', 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'),
                ('android', 'Mozilla/5.0 (Linux; Android 14; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.6834.163 Mobile Safari/537.36')
            ] if is_task else [
                ('android', 'Mozilla/5.0 (Linux; Android 14; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.6834.163 Mobile Safari/537.36'),
                ('ios', 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148')
            ]

            banners = []
            selected_ua = platforms[0][1]

            for plat, ua in platforms:
                params = {
                    'envType': 'telegram',
                    'blockId': block_id,
                    'platform': plat,
                    'language': 'id',
                    'top_domain': 'ton-edge-play.vercel.app',
                    'signature': self.signature,
                    'data_check_string': self.data_check_string,
                    'sdk_version': '2.2.5',
                    'tg_id': self.telegram_id,
                    'tg_platform': plat,
                    'tma_version': '8.0'
                }
                headers = {
                    'User-Agent': ua,
                    'Origin': 'https://ton-edge-play.vercel.app',
                    'Referer': 'https://ton-edge-play.vercel.app/'
                }
                url = f"https://api.adsgram.ai/adv?{urllib.parse.urlencode(params)}"
                r = requests.get(url, headers=headers, timeout=15)
                banners = r.json().get('banners', [])
                if banners:
                    selected_ua = ua
                    break

            if not banners:
                time.sleep(12 if is_task else 15)
                return False

            trackings = banners[0].get('banner', {}).get('trackings', [])
            track_map = {t['name']: t['value'] for t in trackings}
            adv_headers = {
                'User-Agent': selected_ua,
                'Origin': 'https://ton-edge-play.vercel.app',
                'Referer': 'https://ton-edge-play.vercel.app/'
            }

            if 'render' in track_map:
                requests.get(track_map['render'], headers=adv_headers, timeout=10)
            if 'show' in track_map:
                requests.get(track_map['show'], headers=adv_headers, timeout=10)

            if is_task:
                if 'click' in track_map:
                    requests.get(track_map['click'], headers=adv_headers, timeout=10)
                time.sleep(12)
            else:
                time.sleep(15)

            if 'reward' in track_map:
                requests.get(track_map['reward'], headers=adv_headers, timeout=10)
            time.sleep(2)
            return True
        except Exception:
            return False

class GramEdgeBot:
    def __init__(self, init_data: str, session_file: str = None):
        self.init_data = init_data.strip()
        self.session_file = session_file
        user_info = parse_user_from_init_data(self.init_data)
        self.telegram_id = user_info.get("id", 8596999800)
        self.username = user_info.get("username", "") or user_info.get("first_name", "User")
        self.first_name = user_info.get("first_name", self.username)
        self.balance = 0
        
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "Sec-Ch-Ua": '"Not A(Brand";v="8", "Chromium";v="132", "Google Chrome";v="132"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
            "Origin": "https://ton-edge-play.vercel.app",
            "Referer": "https://ton-edge-play.vercel.app/",
            "Sec-Fetch-Site": "cross-site",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7"
        }
        self.ads_engine = AdsgramEngine(self.init_data, self.telegram_id)
        self.running = True

    def refresh_init_data_if_needed(self) -> bool:
        """Memperbarui initData secara otomatis menggunakan Telethon jika sesi tersedia."""
        if not self.session_file or not HAS_TELETHON:
            return False
        
        session_path = os.path.join(BASE_DIR, self.session_file)
        if not os.path.exists(session_path):
            return False

        try:
            log("AUTH", "Memperbarui initData segar via Telethon...", Fore.CYAN)
            new_init_data = fetch_init_data_from_telethon(session_path)
            if new_init_data:
                self.init_data = new_init_data.strip()
                user_info = parse_user_from_init_data(self.init_data)
                self.telegram_id = user_info.get("id", self.telegram_id)
                self.username = user_info.get("username", self.username)
                self.first_name = user_info.get("first_name", self.first_name)
                self.ads_engine = AdsgramEngine(self.init_data, self.telegram_id)
                
                cfg = load_config()
                cfg["init_data"] = self.init_data
                save_config(cfg)
                log("AUTH", f"✓ Berhasil memperbarui initData! User: @{self.username}", Fore.GREEN)
                return True
        except Exception as e:
            log("AUTH", f"Gagal auto-refresh initData: {e}", Fore.RED)
        return False

    def solve_captcha(self) -> bool:
        """Menyelesaikan Human Check Captcha secara otomatis."""
        try:
            log("CAPTCHA", "Mendeteksi Human Check! Mengambil challenge...", Fore.YELLOW)
            r = requests.get(
                f"{API_BASE}/human?telegramId={self.telegram_id}&initData={urllib.parse.quote(self.init_data)}",
                headers=self.headers, verify=False, timeout=20
            )
            d = r.json()
            if not d.get("ok") and not d.get("challenge"):
                log("CAPTCHA", f"Gagal get challenge: {d.get('error')}", Fore.RED)
                return False

            challenge = d.get("challenge", {})
            token = challenge.get("token", "")
            question = challenge.get("question", "")

            # Decode target emoji dari token (bagian payload pertama sebelum titik)
            target_emoji = None
            if token and "." in token:
                part = token.split(".")[0]
                part += "=" * ((4 - len(part) % 4) % 4)
                try:
                    payload = json.loads(base64.urlsafe_b64decode(part).decode("utf-8"))
                    target_emoji = payload.get("e")
                except Exception:
                    pass

            if not target_emoji:
                log("CAPTCHA", "Gagal mengekstrak emoji target dari token.", Fore.RED)
                return False

            log("CAPTCHA", f"Challenge: '{question}' -> Jawaban target: {target_emoji}", Fore.YELLOW)
            # Waktu jeda agar tidak ditolak 'too_fast' oleh server (minimal 2.5 detik)
            time.sleep(2.5)

            r_ver = requests.post(f"{API_BASE}/human", json={
                "telegramId": self.telegram_id,
                "initData": self.init_data,
                "action": "verify",
                "token": token,
                "answer": target_emoji
            }, headers=self.headers, verify=False, timeout=20)
            
            d_ver = r_ver.json()
            if d_ver.get("ok"):
                log("CAPTCHA", "✓ Human Check berhasil diselesaikan!", Fore.GREEN)
                return True
            else:
                log("CAPTCHA", f"Gagal verifikasi captcha: {d_ver.get('error')}", Fore.RED)
                return False
        except Exception as e:
            log("CAPTCHA", f"Error solver captcha: {e}", Fore.RED)
            return False

    def register_or_load(self):
        try:
            body = {
                "telegramId": self.telegram_id,
                "username": self.username,
                "firstName": self.first_name,
                "referCode": "",
                "initData": self.init_data,
                "fp": f"fp_{self.telegram_id}"
            }
            r = requests.post(f"{API_BASE}/user", json=body, headers=self.headers, verify=False, timeout=30)
            d = r.json()
            if d.get("success"):
                u = d.get("user", {})
                self.balance = u.get("egBalance", 0)
                log("USER", f"Login Berhasil! User: @{u.get('username', self.username)} | Saldo: {self.balance} MM$", Fore.GREEN)
                return u
            elif "unauthorized" in str(d.get("error", "")).lower() or "expired" in str(d.get("error", "")).lower():
                log("USER", f"Sesi initData kedaluwarsa ({d.get('error')}).", Fore.YELLOW)
                if self.refresh_init_data_if_needed():
                    return self.register_or_load()
            else:
                log("USER", f"Gagal load user: {d.get('error')}", Fore.RED)
        except Exception as e:
            log("USER", f"Error load user: {e}", Fore.RED)
        return None

    def claim_daily_login(self):
        try:
            r = requests.post(f"{API_BASE}/daily", json={
                "telegramId": self.telegram_id,
                "initData": self.init_data,
                "action": "login"
            }, headers=self.headers, verify=False, timeout=25)
            d = r.json()
            if d.get("success"):
                self.balance = d.get("balance", self.balance)
                log("LOGIN", f"✓ Bonus Login: +{d.get('reward', 0)} MM$ | Saldo: {self.balance} MM$", Fore.GREEN)
            elif "Already claimed" in str(d.get("error", "")):
                log("LOGIN", "Bonus login hari ini sudah diambil.", Fore.YELLOW)
            elif "unauthorized" in str(d.get("error", "")).lower():
                if self.refresh_init_data_if_needed():
                    return self.claim_daily_login()
        except Exception as e:
            log("LOGIN", f"Error claim login: {e}", Fore.RED)

    def check_and_claim_farm(self):
        """Memeriksa farm, memanen jika sudah siap, dan mengembalikan sisa detik panen terdekat."""
        try:
            r = requests.get(
                f"{API_BASE}/farm?telegramId={self.telegram_id}&initData={urllib.parse.quote(self.init_data)}",
                headers=self.headers, verify=False, timeout=25
            )
            d = r.json()
            if not d.get("success"):
                if "unauthorized" in str(d.get("error", "")).lower():
                    if self.refresh_init_data_if_needed():
                        return self.check_and_claim_farm()
                return None

            farm_data = d.get("farm", {})
            now_ms = farm_data.get("now", int(time.time() * 1000))
            farms = farm_data.get("farms", [])
            min_seconds_left = None

            for f in farms:
                fid = f.get("id")
                name = f.get("name", f"Farm #{fid+1}")
                unlocked = f.get("unlocked", False)
                ready_at = f.get("readyAt", 0)

                if unlocked:
                    if now_ms >= ready_at:
                        log("FARM", f"PRIORITAS: Farm {fid+1} ({name}) SIAP PANEN! Memulai panen...", Fore.CYAN)
                        self._do_farm_claim(fid, name)
                    else:
                        s_left = max(0, int((ready_at - now_ms) / 1000))
                        if min_seconds_left is None or s_left < min_seconds_left:
                            min_seconds_left = s_left

            return min_seconds_left
        except Exception as e:
            log("FARM", f"Error check farm: {e}", Fore.RED)
            return None

    def _do_farm_claim(self, slot_id, name):
        networks = ["gigapub", "adsgram_init"]
        for net in networks:
            try:
                r = requests.post(f"{API_BASE}/farm", json={
                    "telegramId": self.telegram_id,
                    "initData": self.init_data,
                    "action": "start",
                    "slot": slot_id,
                    "network": net
                }, headers=self.headers, verify=False, timeout=25)
                d = r.json()

                if d.get("error") == "human_check_required":
                    if self.solve_captcha():
                        return self._do_farm_claim(slot_id, name)
                    return

                if not d.get("success"):
                    continue

                start_time = d.get("startTime")
                sig = d.get("signature")
                log("FARM", f"[{name}] Nonton iklan farm ({net})... (15s)", Fore.MAGENTA)
                time.sleep(15)

                for attempt in range(4):
                    r2 = requests.post(f"{API_BASE}/farm", json={
                        "telegramId": self.telegram_id,
                        "initData": self.init_data,
                        "action": "claim",
                        "slot": slot_id,
                        "network": net,
                        "startTime": start_time,
                        "signature": sig,
                        "viewMs": 15200
                    }, headers=self.headers, verify=False, timeout=25)
                    d2 = r2.json()

                    if d2.get("error") == "human_check_required":
                        if self.solve_captcha():
                            break

                    if d2.get("success"):
                        self.balance = d2.get("balance", self.balance + d2.get("reward", 0))
                        log("FARM", f"✓ [{name}] Panen berhasil! +{d2.get('reward')} MM$ | Saldo: {self.balance} MM$", Fore.GREEN)
                        return
                    elif d2.get("error") == "s2s_pending":
                        time.sleep(3)
                    else:
                        break

            except Exception as e:
                log("FARM", f"Error _do_farm_claim {name}: {e}", Fore.RED)

    def watch_daily_ads(self):
        """Klaim SEMUA iklan harian (GigaPub, Adsgram Task, Adsgram Video) hingga tuntas."""
        try:
            r = requests.get(
                f"{API_BASE}/ads?telegramId={self.telegram_id}&initData={urllib.parse.quote(self.init_data)}",
                headers=self.headers, verify=False, timeout=25
            )
            d = r.json()
            if not d.get("success"):
                if "unauthorized" in str(d.get("error", "")).lower():
                    if self.refresh_init_data_if_needed():
                        return self.watch_daily_ads()
                return

            networks = d.get("networks", [])

            for net_info in networks:
                net_key = net_info.get("network")
                watched = net_info.get("watched", 0)
                limit = net_info.get("limit", 5)

                if watched >= limit:
                    log("ADS", f"[{net_key}] Sudah selesai hari ini ({watched}/{limit})", Fore.YELLOW)
                    continue

                log("ADS", f"=== Mulai klaim [{net_key}] | Progress: {watched}/{limit} ===", Fore.CYAN)

                failed_attempts = 0
                while watched < limit and self.running:
                    self.check_and_claim_farm()

                    try:
                        log("ADS", f"Menonton Iklan [{net_key}] ({watched+1}/{limit}) [Percobaan #{failed_attempts+1}]...", Fore.MAGENTA)

                        r_start = requests.post(f"{API_BASE}/ads", json={
                            "telegramId": self.telegram_id,
                            "initData": self.init_data,
                            "network": net_key,
                            "action": "start"
                        }, headers=self.headers, verify=False, timeout=25)
                        ds = r_start.json()

                        if ds.get("error") == "human_check_required":
                            if self.solve_captcha():
                                time.sleep(2)
                                continue
                            else:
                                break

                        if ds.get("error") == "ad_cooldown":
                            log("ADS", f"[{net_key}] Cooldown antar-iklan, istirahat 12s...", Fore.YELLOW)
                            time.sleep(12)
                            continue

                        if not ds.get("success"):
                            log("ADS", f"[{net_key}] Start error: {ds.get('error')}", Fore.RED)
                            failed_attempts += 1
                            if failed_attempts >= 5:
                                log("ADS", f"[{net_key}] Gagal 5x berturut-turut, lanjut ke iklan berikutnya.", Fore.YELLOW)
                                break
                            time.sleep(10)
                            continue

                        st = ds.get("startTime")
                        sig = ds.get("signature")

                        # Eksekusi AdsEngine & waktu tonton aman
                        view_ms = 15500
                        if net_key == "daily_adsgram_task":
                            has_banner = self.ads_engine.simulate_ad("56002", is_task=True)
                            if not has_banner:
                                log("ADS", f"[{net_key}] Tidak ada banner Adsgram tersedia saat ini (No-fill dari Adsgram). Lanjut ke antrean lain / coba lagi nanti.", Fore.YELLOW)
                                break
                            view_ms = 0
                        elif net_key == "daily_adsgram":
                            self.ads_engine.simulate_ad("37275", is_task=False)
                            time.sleep(15)
                        else:
                            time.sleep(15)

                        claimed = False
                        for attempt in range(1, 12):
                            r_claim = requests.post(f"{API_BASE}/ads", json={
                                "telegramId": self.telegram_id,
                                "initData": self.init_data,
                                "network": net_key,
                                "action": "claim",
                                "startTime": st,
                                "signature": sig,
                                "viewMs": view_ms
                            }, headers=self.headers, verify=False, timeout=25)
                            dc = r_claim.json()

                            if dc.get("error") == "human_check_required":
                                if self.solve_captcha():
                                    time.sleep(2)
                                    continue
                                else:
                                    break

                            if dc.get("error") == "s2s_pending":
                                time.sleep(3)
                                continue

                            if dc.get("success"):
                                watched = dc.get("watched", watched + 1)
                                reward = dc.get("reward", 0)
                                self.balance += reward
                                log("ADS", f"✓ [{net_key}] +{reward} MM$ ({watched}/{limit}) | Saldo: {self.balance} MM$", Fore.GREEN)
                                claimed = True
                                failed_attempts = 0 # reset counter jika sukses
                                break
                            else:
                                log("ADS", f"[{net_key}] Claim response: {dc.get('error')}", Fore.YELLOW)
                                break

                        if not claimed:
                            failed_attempts += 1
                            if failed_attempts >= 4:
                                log("ADS", f"[{net_key}] Sudah dicoba {failed_attempts}x belum berhasil (No fill/limit server). Pindah ke iklan lain.", Fore.YELLOW)
                                break
                            log("ADS", f"[{net_key}] Mencoba ulang (retry #{failed_attempts}/3)... jeda 10s", Fore.CYAN)
                            time.sleep(10)
                        else:
                            # Jeda aman antar klaim yang berhasil
                            time.sleep(12)

                    except Exception as ex:
                        log("ADS", f"[{net_key}] Exception: {ex}", Fore.RED)
                        failed_attempts += 1
                        if failed_attempts >= 3:
                            break
                        time.sleep(10)

        except Exception as e:
            log("ADS", f"Error daily ads: {e}", Fore.RED)

    def run_smart_mode(self):
        """Mode Smart: Selalu memantau & memprioritaskan panen farm, sambil menghabiskan semua daily ads."""
        print(f"\n{Fore.GREEN}═══ GRAM EDGE FARM — SMART AUTO BOT AKTIF ═══{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}User: {self.username} (ID: {self.telegram_id})")
        print(f"Fitur: Auto Panen Farm + Auto Bypass Adsgram S2S + GigaPub + Captcha Solver")
        if self.session_file:
            print(f"Auto-Refresh initData: {Fore.CYAN}AKTIF (via Telethon: {self.session_file}){Style.RESET_ALL}")
        print(f"Tekan Ctrl+C kapan saja untuk berhenti.{Style.RESET_ALL}\n")

        self.register_or_load()
        self.claim_daily_login()

        while self.running:
            try:
                sisa_farm = self.check_and_claim_farm()
                if sisa_farm is not None:
                    jam = sisa_farm // 3600
                    menit = (sisa_farm % 3600) // 60
                    detik = sisa_farm % 60
                    log("FARM", f"Status Farm: Panen berikutnya dalam {jam}j {menit}m {detik}d", Fore.YELLOW)

                self.watch_daily_ads()
                self.register_or_load()

                sisa_farm = self.check_and_claim_farm()
                wait_sec = 30
                if sisa_farm is not None and sisa_farm > 0:
                    wait_sec = min(sisa_farm, 30)
                    jam = sisa_farm // 3600
                    menit = (sisa_farm % 3600) // 60
                    print(f"[*] Standby memantau panen farm ({jam}j {menit}m lagi)...", end="\r")

                for _ in range(wait_sec):
                    if not self.running:
                        break
                    time.sleep(1)

            except Exception as e:
                log("LOOP", f"Error di loop: {e}", Fore.RED)
                time.sleep(5)

def main():
    while True:
        cfg = load_config()
        has_init = bool(cfg.get("init_data"))
        user_info = parse_user_from_init_data(cfg.get("init_data", ""))
        user_label = f"@{user_info.get('username')}" if user_info.get('username') else (user_info.get('first_name') or "Belum Ada")
        
        session_info = f" [{cfg.get('session_file', '')}]" if cfg.get('session_file') else ""
        status_str = f"{user_label}{session_info} (Siap)" if has_init else "Belum Login"

        print(f"""
{Fore.GREEN}╔════════════════════════════════════════════════════════════╗
║             GRAM EDGE FARM — SMART AUTO BOT                ║
║   Smart Farm Priority • Auto Captcha Solver • Daily Ads    ║
╠════════════════════════════════════════════════════════════╣
║  Akun Aktif : {status_str.ljust(44)[:44]}║
╠════════════════════════════════════════════════════════════╣
║  [1] Login Telegram Telethon (Auto Refresh initData)       ║
║  [2] Start Bot                                             ║
║  [0] Keluar                                                ║
╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}""")
        pilih = input("Pilih menu (0-2): ").strip()
        if pilih == "1":
            telethon_login_interactive()
            input("\nTekan Enter untuk kembali ke menu...")
        elif pilih == "2":
            if not has_init:
                print(f"{Fore.YELLOW}Belum ada akun aktif. Silakan login terlebih dahulu via Telethon.{Style.RESET_ALL}")
                telethon_login_interactive()
                cfg = load_config()
            
            if cfg.get("init_data"):
                session_file = cfg.get("session_file")
                bot = GramEdgeBot(cfg.get("init_data"), session_file=session_file)
                try:
                    bot.run_smart_mode()
                except KeyboardInterrupt:
                    print(f"\n{Fore.YELLOW}[SHUTDOWN] Bot dihentikan pengguna.{Style.RESET_ALL}")
            input("\nTekan Enter untuk kembali...")
        elif pilih == "0":
            print("Sampai jumpa!")
            break

if __name__ == "__main__":
    main()
