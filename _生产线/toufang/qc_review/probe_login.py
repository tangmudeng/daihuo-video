# -*- coding: utf-8 -*-
"""probe_login.py — 验证 Playwright 能否复用本机 Chrome 登录态（千川/罗盘）。
路线：拷贝最小 profile（Local State + Cookies + Preferences）到独立目录，
用 Playwright Chromium 打开千川乘方页，看是否跳登录。
只读探测，不改用户 Chrome 任何文件。
"""
import shutil, sys, json
from pathlib import Path

CHROME_UD = Path(r"C:\Users\root\AppData\Local\Google\Chrome\User Data")
WORK = Path(__file__).resolve().parent / ".profile_probe"
URL = ("https://qianchuan.jinritemai.com/overall-prom?aavid=1848390232182019"
       "&campaignType=1&dateRange=2026-12-14%2C2026-12-14&uniTab=ad")

def copy_min_profile(dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "Default" / "Network").mkdir(parents=True, exist_ok=True)
    pairs = [
        (CHROME_UD / "Local State", dst / "Local State"),
        (CHROME_UD / "Default" / "Network" / "Cookies", dst / "Default" / "Network" / "Cookies"),
        (CHROME_UD / "Default" / "Preferences", dst / "Default" / "Preferences"),
    ]
    for src, d in pairs:
        if src.exists():
            shutil.copy2(src, d)
        else:
            print("MISS", src)

def main():
    from playwright.sync_api import sync_playwright
    copy_min_profile(WORK)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(WORK), headless=True,
            args=["--disable-blink-features=AutomationControlled"])
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(6000)
        info = {"url": pg.url, "title": pg.title()}
        body = pg.inner_text("body")[:600]
        info["body_head"] = body
        info["logged_in"] = ("login" not in pg.url.lower()) and ("扫码" not in body) and ("登录" not in body[:200])
        print(json.dumps(info, ensure_ascii=False, indent=1))
        ctx.close()

if __name__ == "__main__":
    main()
