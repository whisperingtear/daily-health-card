#!/usr/bin/env python3
"""每日健康日签：云端高清图片渲染与 Server酱 微信推送脚本。"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import pathlib
import sys
import time
import urllib.parse

import requests


ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
DAILY_DIR = ROOT_DIR / "daily"
INDEX_HTML = ROOT_DIR / "index.html"
META_JSON = DAILY_DIR / "latest.json"
TODAY_PNG = DAILY_DIR / "today.png"


def get_beijing_today() -> str:
    target = os.environ.get("TARGET_DATE", "").strip()
    if target:
        dt.date.fromisoformat(target)
        return target
    tz_bj = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(tz_bj).strftime("%Y-%m-%d")


def render_daily_card(date_str: str) -> dict:
    from playwright.sync_api import sync_playwright

    if not INDEX_HTML.exists():
        raise FileNotFoundError(f"未找到网页文件: {INDEX_HTML}")

    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    file_url = INDEX_HTML.as_uri() + "?" + urllib.parse.urlencode({"date": date_str})

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 1680}, device_scale_factor=1)
        page.goto(file_url, wait_until="networkidle")
        page.wait_for_function("window.__CARD_READY__ === true", timeout=30000)
        # 等待字体加载与重绘稳定
        page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
        page.wait_for_timeout(400)

        data_url = page.evaluate("() => window.__CARD_DATA_URL__")
        meta = page.evaluate("() => window.__CARD_META__")
        browser.close()

    if not data_url or "," not in data_url:
        raise RuntimeError("未能从画布获取高清图片数据")

    png_bytes = base64.b64decode(data_url.split(",", 1)[1])
    TODAY_PNG.write_bytes(png_bytes)

    meta = meta or {}
    meta["date"] = date_str
    meta["image_bytes"] = len(png_bytes)
    META_JSON.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"渲染完成: {TODAY_PNG} ({len(png_bytes)} bytes) | {date_str} | {meta.get('title', '')}")
    return meta


def wait_for_public_image(image_url: str, max_attempts: int = 8, interval_sec: int = 5) -> bool:
    for attempt in range(1, max_attempts + 1):
        try:
            resp = requests.head(image_url, timeout=15, allow_redirects=True)
            if resp.status_code == 200:
                print(f"图片公网校验通过 ({attempt}/{max_attempts}): {image_url}")
                return True
            print(f"等待图片生效 ({attempt}/{max_attempts}): HTTP {resp.status_code}")
        except requests.RequestException as exc:
            print(f"校验图片暂未连通 ({attempt}/{max_attempts}): {exc}")
        if attempt < max_attempts:
            time.sleep(interval_sec)
    return False


def send_serverchan(site_url: str) -> None:
    sendkey = os.environ.get("SERVERCHAN_SENDKEY", "").strip()
    if not sendkey:
        raise RuntimeError("缺少环境变量 SERVERCHAN_SENDKEY，请在 GitHub Secrets 中配置。")

    if not META_JSON.exists():
        raise FileNotFoundError(f"未找到元信息文件: {META_JSON}")

    meta = json.loads(META_JSON.read_text(encoding="utf-8"))
    date_str = meta.get("date") or get_beijing_today()
    weekday = meta.get("weekday", "")
    category = meta.get("category", "每日健康")
    card_title = meta.get("title", "今日健康日签")
    term = meta.get("term", "")
    lunar = meta.get("lunar", "")
    source = meta.get("source", "")

    base_url = site_url.rstrip("/")
    cache_bust = date_str.replace("-", "") + str(int(time.time()) % 10000)
    image_url = f"{base_url}/daily/today.png?v={cache_bust}"
    web_url = f"{base_url}/?date={date_str}"

    wait_for_public_image(image_url)

    month_day = dt.date.fromisoformat(date_str).strftime("%m月%d日").lstrip("0").replace("月0", "月")
    title = f"今日健康日签 · {month_day}（{weekday}）"
    short = f"【{category}】{card_title}"

    desp_lines = [
        f"**{date_str} {weekday}**" + (f" · {lunar}" if lunar else "") + (f" · {term}" if term else ""),
        "",
        f"![今日健康日签]({image_url})",
        "",
        "长按上方高清图片即可直接转发或保存。",
        "",
        f"需要换一条科普、换配色或添一句附言：[点这里打开网页版]({web_url})",
    ]
    if source:
        desp_lines.extend(["", f"参考口径：{source}"])

    api_url = f"https://sctapi.ftqq.com/{sendkey}.send"
    payload = {
        "title": title,
        "short": short,
        "desp": "\n".join(desp_lines),
        "noip": 1,
    }

    resp = requests.post(api_url, data=payload, timeout=20)
    resp.raise_for_status()
    result = resp.json()
    if result.get("code") != 0:
        raise RuntimeError(f"Server酱 推送返回失败: {result}")

    print(f"Server酱 推送成功: {title} | {short}")


def main() -> int:
    parser = argparse.ArgumentParser(description="每日健康日签渲染与推送")
    parser.add_argument("--mode", choices=["render", "notify"], required=True)
    parser.add_argument("--site-url", default="", help="部署后的公网页面基础 URL")
    args = parser.parse_args()

    if args.mode == "render":
        render_daily_card(get_beijing_today())
    elif args.mode == "notify":
        site_url = args.site_url.strip() or os.environ.get("SITE_URL", "").strip()
        if not site_url:
            raise RuntimeError("缺少 --site-url 或环境变量 SITE_URL")
        send_serverchan(site_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
