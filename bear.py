"""Bear Farm (@BEAR_FARM_1_BOT) automation bot: Telethon Login + Chrome CDP."""

import argparse
import asyncio
import base64
import json
import os
import random
import sys
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeoutError
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.tl.functions.messages import RequestWebViewRequest


CDP_URL = "http://localhost:9222"
APP_HOST = "bear-farm-earn.vercel.app"
BOT_USERNAME = "@BEAR_FARM_1_BOT"
BASE_DIR = Path(__file__).resolve().parent
SESSION_PATH = str(BASE_DIR / "bear_farm")
CONFIG_PATH = BASE_DIR / "telethon_config.json"


def log(msg: str) -> None:
    now = datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {msg}", flush=True)


DEFAULT_API_ID = 2040
DEFAULT_API_HASH = "b18441a1ff607e10a989891a5462e627"


def load_telethon_config() -> tuple[int, str]:
    """Load Telegram API ID and API Hash (uses default public client if not set)."""
    api_id = os.environ.get("TG_API_ID") or DEFAULT_API_ID
    api_hash = os.environ.get("TG_API_HASH") or DEFAULT_API_HASH
    return int(api_id), str(api_hash)


async def telethon_login_and_get_webview() -> str:
    """Login via Telethon (No HP -> OTP) and fetch Bear Farm WebView URL."""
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
    log(f"Login Telethon berhasil sebagai: {me.first_name} (@{me.username or me.id})")

    res = await client(
        RequestWebViewRequest(
            peer=BOT_USERNAME,
            bot=BOT_USERNAME,
            platform="web",
            url=f"https://{APP_HOST}/",
        )
    )
    await client.disconnect()
    return res.url


def find_bear_farm_frame(playwright) -> tuple[Page, object]:
    """Connect to Chrome CDP and locate the Bear Farm iframe."""
    browser = playwright.chromium.connect_over_cdp(CDP_URL)
    for context in browser.contexts:
        for page in context.pages:
            if "web.telegram.org" in page.url:
                iframe_el = page.locator(f'iframe[src*="{APP_HOST}"]').first
                if iframe_el.count() > 0:
                    return page, page.frame_locator(f'iframe[src*="{APP_HOST}"]').first
            for frame in page.frames:
                if APP_HOST in frame.url:
                    return page, frame
    raise RuntimeError(
        f"Tidak menemukan mini-app {APP_HOST} di Chrome ({CDP_URL}). "
        "Pastikan Telegram Web sudah terbuka dan mini-app @BEAR_FARM_1_BOT sudah dijalankan."
    )


def dismiss_modals(page: Page, frame) -> None:
    """Close any blocking modal overlay (z-[100] or dialog) if present."""
    modal = frame.locator("div.fixed.inset-0").first
    if modal.count() > 0 and modal.is_visible():
        btn = modal.locator("button").first
        if btn.count() > 0 and btn.is_visible():
            btn.click()
            page.wait_for_timeout(800)


def navigate_tab(page: Page, frame, href: str) -> None:
    """Click bottom navigation tab by href, or goto directly in standalone mode."""
    dismiss_modals(page, frame)
    link = frame.locator(f'a[href="{href}"]').last
    if link.count() > 0:
        link.click(force=True)
        page.wait_for_timeout(1500)
    if frame is page and not page.url.endswith(href):
        page.goto(f"https://{APP_HOST}{href}", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)


def get_balance(frame) -> str:
    """Read current BFT balance text if visible."""
    try:
        text = frame.locator("body").inner_text()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        for i, line in enumerate(lines):
            if "Balance:" in line:
                return line
            if line == "BFT" and i > 0 and lines[i - 1].replace(",", "").replace(".", "").isdigit():
                return f"{lines[i - 1]} BFT"
    except Exception:
        pass
    return "Unknown"


def claim_daily_reward(page: Page, frame) -> bool:
    """Claim daily reward on Farm (/) page if available."""
    navigate_tab(page, frame, "/")
    dismiss_modals(page, frame)
    btn = frame.locator('button:has-text("Claim day")').first
    if btn.count() > 0 and btn.is_visible() and btn.is_enabled():
        label = btn.inner_text().strip()
        log(f"Daily Reward tersedia: '{label}' -> Mengklaim...")
        btn.click()
        page.wait_for_timeout(2000)
        dismiss_modals(page, frame)
        log("Daily Reward berhasil diklaim!")
        return True
    log("Daily Reward: belum tersedia / sudah diklaim hari ini.")
    return False


def handle_mining(page: Page, frame) -> bool:
    """Claim finished mining cycle and/or start mining on Farm (/) page."""
    navigate_tab(page, frame, "/")
    dismiss_modals(page, frame)
    changed = False

    claim_btn = frame.locator('button:has-text("Claim")').filter(
        has_not_text="Claim day"
    ).first
    if claim_btn.count() > 0 and claim_btn.is_visible() and claim_btn.is_enabled():
        label = claim_btn.inner_text().strip()
        log(f"Mining selesai! Menekan '{label}'...")
        claim_btn.click()
        page.wait_for_timeout(2500)
        dismiss_modals(page, frame)
        log("Mining berhasil diklaim!")
        changed = True

    start_btn = frame.locator('button:has-text("Start mining")').first
    if start_btn.count() > 0 and start_btn.is_visible() and start_btn.is_enabled():
        log("Memulai siklus mining baru...")
        start_btn.click()
        page.wait_for_timeout(2500)
        dismiss_modals(page, frame)
        log("Mining dimulai!")
        changed = True
    else:
        log("Mining sedang berjalan (belum waktunya claim).")

    return changed


def handle_tasks(page: Page, frame, context) -> int:
    """Start, verify, and claim all available tasks in Main & Partner tabs."""
    navigate_tab(page, frame, "/tasks")
    claimed_count = 0

    for tab_name in ["Main"]:
        dismiss_modals(page, frame)
        tab_btn = frame.locator(f'button:has-text("{tab_name}")').first
        if tab_btn.count() > 0 and tab_btn.is_visible():
            tab_btn.click()
            page.wait_for_timeout(1200)

        for _ in range(25):
            dismiss_modals(page, frame)
            start_btn = frame.locator('button:has-text("Start")').first
            if start_btn.count() == 0 or not start_btn.is_visible() or not start_btn.is_enabled():
                break
            pages_before = len(context.pages)
            log(f"[{tab_name}] Menjalankan task 'Start'...")
            start_btn.click()
            page.wait_for_timeout(2000)
            if len(context.pages) > pages_before:
                for p in context.pages[pages_before:]:
                    try:
                        p.close()
                    except Exception:
                        pass
            dismiss_modals(page, frame)
            page.wait_for_timeout(1000)

        for action_text in ["Verify", "Claim"]:
            for _ in range(25):
                dismiss_modals(page, frame)
                btn = frame.locator(f'button:has-text("{action_text}")').first
                if btn.count() == 0 or not btn.is_visible() or not btn.is_enabled():
                    break
                log(f"[{tab_name}] Menekan '{action_text}'...")
                btn.click()
                page.wait_for_timeout(2000)
                dismiss_modals(page, frame)
                claimed_count += 1

    log(f"Tasks selesai dicek. Total claim/verify: {claimed_count}")
    return claimed_count


def handle_watch_ads(page: Page, frame, max_ads: int = 50) -> int:
    """Watch all available ads across all cards on /ads page."""
    navigate_tab(page, frame, "/ads")
    try:
        frame.locator('button:has-text("Watch")').first.wait_for(state="visible", timeout=10000)
    except PlaywrightTimeoutError:
        body_preview = frame.locator("body").inner_text()[:300].replace("\n", " | ")
        log(f"Watch & Earn: tidak ada tombol 'Watch ad' yang muncul. Isi halaman: {body_preview}")
        return 0
    watched = 0
    card_idx = 0

    for _ in range(max_ads):
        dismiss_modals(page, frame)
        watch_btns = frame.locator('button:has-text("Watch"):not([disabled])')
        total = watch_btns.count()
        if total == 0 or card_idx >= total:
            break
        btn = watch_btns.nth(card_idx)
        if not btn.is_visible():
            card_idx += 1
            continue
        log(f"Menonton iklan (kartu #{card_idx + 1}, total iklan #{watched + 1})...")
        btn.click()
        page.wait_for_timeout(18000)
        if frame.locator('text="No ad right now"').count() > 0:
            log(f"Kartu #{card_idx + 1} kosong ('No ad right now'), lanjut ke kartu berikutnya...")
            dismiss_modals(page, frame)
            card_idx += 1
            continue
        dismiss_modals(page, frame)
        watched += 1

    log(f"Watch & Earn selesai. Iklan ditonton: {watched}")
    return watched


def run_until_done(page: Page, frame, context, skip_browser_ads: bool = False) -> None:
    """Run all claims repeatedly until nothing is left for today."""
    pass_num = 1
    while True:
        log(f"=== Pass #{pass_num} | Balance: {get_balance(frame)} ===")
        daily = claim_daily_reward(page, frame)
        mining = handle_mining(page, frame)
        tasks = handle_tasks(page, frame, context)
        ads = 0 if skip_browser_ads else handle_watch_ads(page, frame)

        if not daily and not mining and tasks == 0 and ads == 0:
            log("Semua task, daily reward, dan iklan hari ini sudah TUNTAS! Tidak ada yang tersisa sampai reset besok.")
            break
        pass_num += 1
        page.wait_for_timeout(2000)


def watch_ads_http(webview_url: str, max_ads: int = 5) -> int:
    """Simulate Adsgram ad watching via pure HTTP requests (like hero_rpg_bot)."""
    frag = urllib.parse.urlparse(webview_url).fragment
    init_data = urllib.parse.parse_qs(frag).get("tgWebAppData", [""])[0]
    if not init_data:
        return 0
    parsed = urllib.parse.parse_qs(init_data)
    user_str = parsed.get("user", ["{}"])[0]
    try:
        tg_id = str(json.loads(user_str).get("id", ""))
    except Exception:
        tg_id = ""
    auth_date = parsed.get("auth_date", [""])[0]
    query_id = parsed.get("query_id", [""])[0]
    signature = parsed.get("signature", [""])[0]
    check_str = f"auth_date={auth_date}\nquery_id={query_id}\nuser={user_str}"
    data_check = base64.b64encode(check_str.encode("utf-8")).decode("utf-8")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Referer": f"https://{APP_HOST}/",
        "Origin": f"https://{APP_HOST}",
    }

    watched = 0
    for block_id in ["55403", "55404"]:
        for _ in range(max_ads):
            params = {
                "envType": "telegram",
                "blockId": block_id,
                "platform": "Win32",
                "language": "en",
                "top_domain": APP_HOST,
                "signature": signature,
                "data_check_string": data_check,
                "sdk_version": "2.2.5",
                "tg_id": tg_id,
                "tg_platform": "web",
                "tma_version": "9.6",
                "request_id": "".join(str(random.randint(0, 9)) for _ in range(29)),
            }
            try:
                r = requests.get("https://api.adsgram.ai/adv", params=params, headers=headers, timeout=10)
                banners = r.json().get("banners", []) if r.status_code == 200 else []
                if not banners:
                    break
                trackings = banners[0].get("banner", {}).get("trackings", [])
                track_map = {t["name"]: t["value"] for t in trackings}
                if "render" in track_map:
                    requests.get(track_map["render"], headers=headers, timeout=10)
                time.sleep(random.uniform(0.3, 0.7))
                if "show" in track_map:
                    requests.get(track_map["show"], headers=headers, timeout=10)
                time.sleep(random.uniform(12.5, 14.5))
                if "reward" in track_map:
                    requests.get(track_map["reward"], headers=headers, timeout=10)
                watched += 1
                log(f"[HTTP Adsgram block {block_id}] Iklan #{watched} selesai ditonton.")
            except Exception as e:
                log(f"[HTTP Adsgram] Error: {e}")
                break
    return watched


def run_telethon_mode(once: bool = False, interval_sec: int = 300) -> None:
    """Login Telethon, open WebView headlessly, and run bot."""
    webview_url = asyncio.run(telethon_login_and_get_webview())
    log("Menjalankan Bear Farm di background (headless)...")
    with sync_playwright() as p:
        profile_dir = str(BASE_DIR / "chrome_profile")
        context = p.chromium.launch_persistent_context(
            user_data_dir=profile_dir,
            channel="chrome",
            headless=True,
            locale="id-ID",
            args=["--disable-blink-features=AutomationControlled"],
            viewport={"width": 430, "height": 860},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            window.chrome = window.chrome || { runtime: {} };
            Object.defineProperty(navigator, 'languages', { get: () => ['id-ID', 'id', 'en-US', 'en'] });
            Object.defineProperty(window, 'outerWidth', { get: () => 430 });
            Object.defineProperty(window, 'outerHeight', { get: () => 860 });
        """)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(webview_url, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

        while True:
            try:
                run_until_done(page, page, context, skip_browser_ads=False)
                navigate_tab(page, page, "/")
                log(f"Balance akhir: {get_balance(page)}")
            except PlaywrightTimeoutError as e:
                log(f"Timeout: {e}")
            except Exception as e:
                log(f"Error: {e}")

            if once:
                break
            log(f"Menunggu {interval_sec} detik untuk cek siklus mining / reset berikutnya...")
            time.sleep(interval_sec)

        try:
            context.close()
        except Exception:
            pass


def run_cdp_mode(once: bool = False, interval_sec: int = 300) -> None:
    """Connect to existing Chrome CDP port 9222 and run bot."""
    with sync_playwright() as p:
        while True:
            try:
                page, frame = find_bear_farm_frame(p)
                run_until_done(page, frame, page.context)
                log(f"Balance akhir: {get_balance(frame)}")
            except PlaywrightTimeoutError as e:
                log(f"Timeout: {e}")
            except Exception as e:
                log(f"Error: {e}")

            if once:
                break
            log(f"Menunggu {interval_sec} detik untuk cek siklus mining / reset berikutnya...")
            time.sleep(interval_sec)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bear Farm (@BEAR_FARM_1_BOT) Auto-Claim Bot")
    parser.add_argument("--once", action="store_true", help="Jalankan sampai tuntas 1x lalu keluar")
    parser.add_argument("--interval", type=int, default=300, help="Jeda antar siklus dalam detik (default: 300)")
    parser.add_argument("--mode", choices=["telethon", "cdp"], help="Pilih mode langsung tanpa menu")
    args = parser.parse_args()

    mode = args.mode
    if not mode:
        print("\n=== BEAR FARM BOT (@BEAR_FARM_1_BOT) ===")
        print("1. Login Telethon (No HP -> OTP -> Start Bot)")
        print("2. Start Bot via Chrome CDP (port 9222)")
        choice = input("Pilih menu [1/2]: ").strip()
        mode = "telethon" if choice == "1" else "cdp"

    try:
        if mode == "telethon":
            run_telethon_mode(once=args.once, interval_sec=args.interval)
        else:
            run_cdp_mode(once=args.once, interval_sec=args.interval)
    except KeyboardInterrupt:
        log("Bot dihentikan oleh user.")
        sys.exit(0)


if __name__ == "__main__":
    main()
