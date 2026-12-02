import os
import sys
import re
import json
import time
import asyncio
import urllib.parse
from datetime import datetime
import requests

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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "config.json")
BASE_URL = "https://farm.treasuremine.fun/api"

BOT_USERNAME = "redtube_farm_bot"
BOT_SHORT_NAME = "FARM"

DEFAULT_API_ID = 2040
DEFAULT_API_HASH = "b18441a1ff607e10a989891a5462e627"

# Jeda waktu aman untuk verifikasi iklan (minimal server 8-10 detik)
AD_WATCH_DELAY = 12

DAILY_AD_NETWORKS = [
    {"id": "adsgramDaily",   "label": "Adsgram Daily",   "limit": 5,  "counterField": "adsgramDailyCountToday",   "reward": 15},
    {"id": "adsgramSpecial", "label": "Special Ads",     "limit": 10, "counterField": "adsgramSpecialCountToday", "reward": 20},
    {"id": "giga",           "label": "GigaPub",         "limit": 10, "counterField": "gigaCountToday",           "reward": 10}
]

def log(tag, msg, color=Fore.WHITE):
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] [{tag}] {color}{msg}{Style.RESET_ALL}")

def load_config():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_config(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def parse_user_from_init_data(init_data: str):
    parsed = urllib.parse.parse_qs(init_data)
    user_str = parsed.get("user", [""])[0]
    if user_str:
        try:
            return json.loads(user_str)
        except Exception:
            pass
    return {}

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
    clean_phone = re.sub(r'\D', '', phone)
    session_name = f"tele_{clean_phone}" if clean_phone else "redtube_telethon"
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
        cfg["login_type"] = "telethon"
        cfg["session_file"] = session_file
        cfg["api_id"] = api_id
        cfg["api_hash"] = api_hash
        cfg["init_data"] = init_data
        save_config(cfg)
        log("TELETHON", f"✓ Sesi ({session_file}) dan initData berhasil disimpan!", Fore.GREEN)
        return cfg
    except Exception as e:
        log("TELETHON", f"Gagal login Telethon: {e}", Fore.RED)
        return None
    finally:
        loop.close()

class RedtubeBot:
    def __init__(self, init_data, session_file=None):
        self.init_data = init_data
        self.session_file = session_file
        self.ads_locked_until = 0
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Origin": "https://farm.treasuremine.fun",
            "Referer": "https://farm.treasuremine.fun/"
        })

    def refresh_init_data_if_needed(self) -> bool:
        """Memperbarui initData secara otomatis via Telethon jika sesi tersedia."""
        if not self.session_file or not HAS_TELETHON:
            return False
        
        session_path = os.path.join(BASE_DIR, self.session_file)
        if not os.path.exists(session_path):
            return False

        try:
            log("AUTH", "Memperbarui initData segar via Telethon untuk Redtube...", Fore.CYAN)
            new_init_data = fetch_init_data_from_telethon(session_path)
            if new_init_data:
                self.init_data = new_init_data.strip()
                cfg = load_config()
                cfg["init_data"] = self.init_data
                save_config(cfg)
                user_info = parse_user_from_init_data(self.init_data)
                u_name = user_info.get("username") or user_info.get("first_name", "User")
                log("AUTH", f"✓ Berhasil memperbarui initData! User: @{u_name}", Fore.GREEN)
                return True
        except Exception as e:
            log("AUTH", f"Gagal auto-refresh initData: {e}", Fore.RED)
        return False

    def post(self, endpoint, payload=None, retry_auth=True):
        if payload is None:
            payload = {}
        payload["initData"] = self.init_data
        url = f"{BASE_URL}/{endpoint}"
        try:
            res = self.session.post(url, json=payload, timeout=25)
            data = res.json()
            if not data.get("ok") and retry_auth and ("unauthorized" in str(data.get("error", "")).lower() or "missing_init_data" in str(data.get("reason", "")).lower()):
                log("AUTH", f"Sesi initData kedaluwarsa ({data.get('error')}).", Fore.YELLOW)
                if self.refresh_init_data_if_needed():
                    return self.post(endpoint, payload, retry_auth=False)
            return data
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def init_user(self):
        res = self.post("user", {"action": "init"})
        if res.get("ok"):
            u = res.get("user", {})
            name = u.get("firstName", "") or u.get("username", "User")
            balance = u.get("rdcBalance", 0)
            streak = u.get("streakCount", 0)
            claims_today = u.get("gameClaimsToday", 0)
            log("USER", f"Login Berhasil! User: {name} | Saldo: {balance} RDC | Streak: {streak} | Game Claims: {claims_today}/20", Fore.GREEN)
            return res
        else:
            log("USER", f"Gagal init user: {res.get('error')}", Fore.RED)
            return None

    def check_and_claim_farm(self):
        """Memeriksa farm dan mengklaim jika sudah siap. Mengembalikan sisa waktu panen terdekat (dalam detik)."""
        farm_state = self.post("earn", {"action": "farmState"})
        if not farm_state.get("ok"):
            return None

        farms = farm_state.get("farms", [])
        now_ts = farm_state.get("now", int(time.time() * 1000))
        min_seconds_left = None

        for f in farms:
            f_id = f.get("id")
            name = f.get("name", f"Farm #{f_id}")
            unlocked = f.get("unlocked", False)
            next_claim = f.get("nextClaimAt")

            if not unlocked:
                continue

            if next_claim is None or now_ts >= next_claim:
                log("FARM", f"PRIORITAS: Farm [{name}] SIAP PANEN! Langsung memanen...", Fore.CYAN)
                st = self.post("earn", {"action": "farmStart", "farmId": f_id})
                if st.get("ok"):
                    time.sleep(AD_WATCH_DELAY)
                    claim_body = {
                        "action": "farmClaim",
                        "farmId": f_id,
                        "startTime": st.get("startTime"),
                        "signature": st.get("signature")
                    }
                    cl = self.post("earn", claim_body)
                    if cl.get("ok"):
                        log("FARM", f"✓ Sukses Panen [{name}]: +{cl.get('reward', 0)} RDC | Saldo: {cl.get('balance', '?')} RDC", Fore.GREEN)
                    else:
                        log("FARM", f"[-] Gagal panen [{name}]: {cl.get('error')}", Fore.RED)
                else:
                    log("FARM", f"[-] Gagal start panen [{name}]: {st.get('error')}", Fore.RED)
            else:
                s_left = max(0, int((next_claim - now_ts) / 1000))
                if min_seconds_left is None or s_left < min_seconds_left:
                    min_seconds_left = s_left

        return min_seconds_left

    def check_and_spin(self):
        """Mengecek free spin harian dan memutar jika tersedia."""
        user_res = self.post("user", {"action": "init"})
        if not user_res.get("ok"):
            return

        user = user_res.get("user", {})
        now_ts = int(time.time() * 1000)
        recent_spins = user.get("recentSpinTimes", [])
        SPIN_COOLDOWN_MS = 2 * 60 * 60 * 1000 # 2 jam

        can_spin = False
        if not recent_spins:
            can_spin = True
        else:
            last_spin = max(recent_spins)
            if now_ts - last_spin >= SPIN_COOLDOWN_MS:
                can_spin = True

        if can_spin:
            log("SPIN", "Free Lucky Spin TERSEDIA! Memutar roda...", Fore.CYAN)
            st = self.post("earn", {"action": "spinStart"})
            if st.get("ok"):
                time.sleep(AD_WATCH_DELAY)
                # Action yang benar adalah "spin" (bukan "spinClaim")
                cl = self.post("earn", {
                    "action": "spin",
                    "startTime": st.get("startTime"),
                    "signature": st.get("signature")
                })
                if cl.get("ok"):
                    log("SPIN", f"✓ Spin Berhasil: +{cl.get('reward')} RDC! | Saldo: {cl.get('balance', '?')} RDC", Fore.GREEN)
                else:
                    log("SPIN", f"[-] Gagal claim spin: {cl.get('error')}", Fore.RED)
            else:
                log("SPIN", f"[-] Gagal start spin: {st.get('error')}", Fore.RED)

    def auto_daily_ads(self):
        """Menghabiskan jatah iklan harian jika ada yang belum selesai."""
        now_ms = int(time.time() * 1000)
        if self.ads_locked_until and now_ms < self.ads_locked_until:
            sisa = max(1, int((self.ads_locked_until - now_ms) / 1000))
            menit, detik = divmod(sisa, 60)
            log("ADS", f"Daily Ads sedang terkunci (ads_locked). Tunggu {menit}m {detik}d lagi.", Fore.YELLOW)
            return

        u_res = self.post("user", {"action": "init"})
        if not u_res.get("ok"):
            return

        user = u_res.get("user", {})
        server_locked_until = user.get("adsLockedUntil")
        if server_locked_until and now_ms < server_locked_until:
            self.ads_locked_until = server_locked_until
            sisa = max(1, int((server_locked_until - now_ms) / 1000))
            menit, detik = divmod(sisa, 60)
            log("ADS", f"Daily Ads terkunci oleh server. Tunggu {menit}m {detik}d lagi.", Fore.YELLOW)
            return

        for net in DAILY_AD_NETWORKS:
            ad_id = net["id"]
            label = net["label"]
            limit = net["limit"]
            field = net["counterField"]
            watched = user.get(field, 0)

            if watched >= limit:
                log("ADS", f"[{label}] Sudah selesai hari ini ({watched}/{limit}). Skip.", Fore.YELLOW)
                continue

            log("ADS", f"Menjalankan misi Daily Ads: [{label}] (Progress: {watched}/{limit})...", Fore.YELLOW)
            while watched < limit:
                self.check_and_claim_farm()

                # Action yang benar: "adStart" (bukan "adCardStart")
                show_start = int(time.time() * 1000)
                st = self.post("earn", {"action": "adStart", "network": ad_id})
                if not st.get("ok"):
                    err = str(st.get("error", ""))
                    log("ADS", f"[-] [{label}] adStart gagal: {err}", Fore.RED)
                    if "ads_locked" in err:
                        self.ads_locked_until = st.get("adsLockedUntil") or (int(time.time() * 1000) + 5 * 60 * 1000)
                        log("ADS", "[-] Daily Ads terkunci (ads_locked). Menunda semua misi iklan.", Fore.YELLOW)
                        return
                    if any(x in err for x in ["cycle_cooldown", "daily_limit", "limit"]):
                        log("ADS", f"[-] [{label}] Selesai / Sedang cooldown.", Fore.YELLOW)
                        break
                    time.sleep(5)
                    break

                # Simulasi menonton iklan
                time.sleep(AD_WATCH_DELAY)
                view_ms = int(time.time() * 1000) - show_start

                # Action yang benar: "claimAdReward" (bukan "adCardClaim"), + viewMs
                cl = self.post("earn", {
                    "action": "claimAdReward",
                    "network": ad_id,
                    "startTime": st.get("startTime"),
                    "signature": st.get("signature"),
                    "viewMs": view_ms
                })

                # Retry jika "ad_not_confirmed" (server AdsGram belum konfirmasi)
                for retry in range(7):
                    if not (cl and cl.get("error") == "ad_not_confirmed"):
                        break
                    log("ADS", f"[-] [{label}] Menunggu konfirmasi iklan dari server... ({retry+1}/7)", Fore.YELLOW)
                    time.sleep(1500 / 1000)
                    cl = self.post("earn", {
                        "action": "claimAdReward",
                        "network": ad_id,
                        "startTime": st.get("startTime"),
                        "signature": st.get("signature"),
                        "viewMs": view_ms
                    })

                if cl and cl.get("ok"):
                    watched = cl.get("countToday", watched + 1)
                    log("ADS", f"✓ [{label}] Berhasil: +{cl.get('reward')} RDC ({watched}/{cl.get('dailyLimit', limit)}) | Saldo: {cl.get('balance', '?')} RDC", Fore.GREEN)
                    time.sleep(2)
                else:
                    err_cl = str(cl.get("error", "")) if cl else "no response"
                    log("ADS", f"[-] [{label}] Gagal claimAdReward: {err_cl}", Fore.RED)
                    if "ads_locked" in err_cl:
                        self.ads_locked_until = (cl.get("adsLockedUntil") if cl else None) or (int(time.time() * 1000) + 5 * 60 * 1000)
                        log("ADS", "[-] Daily Ads terkunci (ads_locked). Menunda semua misi iklan.", Fore.YELLOW)
                        return
                    break

    def play_one_game_round(self):
        """Memainkan 1 sesi game (125 detik)."""
        st = self.post("earn", {"action": "gameStart"})
        if not st.get("ok"):
            return False, st.get("error")

        start_time = st.get("startTime")
        signature = st.get("signature")

        log("GAME", "Game ronde sedang berjalan (125 detik server-side)...", Fore.CYAN)
        for s in range(125, 0, -5):
            print(f"    Sisa waktu gameplay: {s}s ...", end="\r")
            time.sleep(5)

        log("GAME", "Gameplay selesai! Mengambil reward game...", Fore.YELLOW)
        ad_tok = self.post("earn", {"action": "gameAdStart"})
        if not ad_tok.get("ok"):
            return False, ad_tok.get("error")

        time.sleep(AD_WATCH_DELAY)
        claim_res = self.post("earn", {
            "action": "gameClaim",
            "startTime": start_time,
            "signature": signature,
            "adStartTime": ad_tok.get("startTime"),
            "adSignature": ad_tok.get("signature")
        })

        if claim_res.get("ok"):
            log("GAME", f"✓ Sukses Klaim Game Reward: +{claim_res.get('reward')} RDC!", Fore.GREEN)
            return True, None
        else:
            return False, claim_res.get("error")

    def run_smart_mode(self):
        """Mode Pintar: Terus memantau farm, panen saat siap, sambil mengisi waktu dengan Daily Ads & Game."""
        print(f"\n{Fore.GREEN}════════════════════════════════════════════════════{Style.RESET_ALL}")
        print(f"{Fore.GREEN}     SMART BOT AKTIF (FARM PRIORITY + ADS & GAME){Style.RESET_ALL}")
        if self.session_file:
            print(f"Auto-Refresh initData: {Fore.CYAN}AKTIF (via Telethon: {self.session_file}){Style.RESET_ALL}")
        print(f"{Fore.GREEN}════════════════════════════════════════════════════{Style.RESET_ALL}\n")
        
        try:
            while True:
                # 1. Prioritas Utama: Panen Farm
                sisa_farm = self.check_and_claim_farm()
                if sisa_farm is not None:
                    jam = sisa_farm // 3600
                    menit = (sisa_farm % 3600) // 60
                    detik = sisa_farm % 60
                    log("FARM", f"Status Panen: Sisa waktu panen berikutnya {jam}j {menit}m {detik}d", Fore.YELLOW)

                # 2. Cek Lucky Spin (jika sudah 2 jam)
                self.check_and_spin()

                # 3. Kerjakan Daily Ads jika ada yang belum selesai
                self.auto_daily_ads()

                # 4. Cek apakah limit game hari ini masih ada
                u_res = self.post("user", {"action": "init"})
                user = u_res.get("user", {}) if u_res.get("ok") else {}
                game_claims = user.get("gameClaimsToday", 0)

                if game_claims < 20:
                    log("GAME", f"Memainkan game untuk mengisi waktu ({game_claims}/20 claims hari ini)...", Fore.MAGENTA)
                    ok, err = self.play_one_game_round()
                    if not ok and err and "daily_max" in str(err):
                        log("GAME", "Limit harian game tercapai.", Fore.YELLOW)
                else:
                    sisa_farm = self.check_and_claim_farm()
                    if sisa_farm is not None and sisa_farm > 0:
                        wait_sec = min(sisa_farm, 30)
                        jam = sisa_farm // 3600
                        menit = (sisa_farm % 3600) // 60
                        print(f"[*] Semua tugas harian selesai. Siaga memantau panen ({jam}j {menit}m lagi)...", end="\r")
                        time.sleep(wait_sec)
                    else:
                        time.sleep(10)

        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}[!] Smart Bot dihentikan pengguna.{Style.RESET_ALL}")

def main_menu():
    while True:
        cfg = load_config()
        has_init = bool(cfg.get("init_data"))
        user_info = parse_user_from_init_data(cfg.get("init_data", ""))
        user_label = f"@{user_info.get('username')}" if user_info.get('username') else (user_info.get('first_name') or "Belum Ada")
        
        session_info = f" [{cfg.get('session_file', '')}]" if cfg.get('session_file') else ""
        status_str = f"{user_label}{session_info} (Siap)" if has_init else "Belum Login"

        print(f"""
{Fore.RED}╔════════════════════════════════════════════════════════════╗
║             REDTUBE FARM — SMART AUTO BOT                  ║
║   Smart Farm Priority • Lucky Spin • Daily Ads & Game      ║
╠════════════════════════════════════════════════════════════╣
║  Akun Aktif : {status_str.ljust(44)[:44]}║
╠════════════════════════════════════════════════════════════╣
║  [1] Login Telegram Telethon (Auto Refresh initData)       ║
║  [2] Start Bot                                             ║
║  [0] Keluar                                                ║
╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}""")
        pilihan = input("Pilih menu (0-2): ").strip()

        if pilihan == "1":
            telethon_login_interactive()
            input("\nTekan Enter untuk kembali ke menu...")
        elif pilihan == "2":
            if not has_init:
                print(f"{Fore.YELLOW}[!] Belum ada akun aktif. Silakan login terlebih dahulu via Telethon.{Style.RESET_ALL}")
                telethon_login_interactive()
                cfg = load_config()
            
            if cfg.get("init_data"):
                session_file = cfg.get("session_file")
                bot = RedtubeBot(cfg.get("init_data"), session_file=session_file)
                bot.init_user()
                bot.run_smart_mode()
            input("\nTekan Enter untuk kembali...")
        elif pilihan == "0" or pilihan == "3":
            print("Sampai jumpa!")
            sys.exit(0)
        else:
            print("Pilihan tidak valid.")
            time.sleep(1)

if __name__ == "__main__":
    main_menu()
