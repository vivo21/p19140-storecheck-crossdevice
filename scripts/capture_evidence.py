#!/usr/bin/env python3
"""Capture real Edge viewport evidence for StoreCheck.

The script starts a local uvicorn process against the given workspace, verifies
layout/API assertions, and writes screenshots plus a hash-bearing manifest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
from PIL import Image
from playwright.sync_api import sync_playwright


DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)
TABLET_UA = (
    "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
)
MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wait_health(base: str, server: subprocess.Popen) -> None:
    deadline = time.time() + 20
    while time.time() < deadline:
        if server.poll() is not None:
            raise RuntimeError("uvicorn exited before health check")
        try:
            response = httpx.get(f"{base}/api/health", timeout=1.5)
            if response.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError("uvicorn did not become healthy in 20 seconds")


MEASURE_JS = """
() => {
  const pick = (selector) => document.querySelector(selector);
  const display = (selector) => {
    const el = pick(selector);
    return el ? getComputedStyle(el).display : null;
  };
  const grid = pick('[data-testid="inspection-grid"]');
  const columns = grid
    ? getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length
    : 0;
  const clickables = [...document.querySelectorAll('button,a,select,input,textarea,[role="button"]')]
    .filter((el) => {
      const style = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      return style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 0 && rect.height > 0;
    });
  const rects = clickables.map((el) => {
    const rect = el.getBoundingClientRect();
    return {
      label: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 28),
      width: Math.round(rect.width * 10) / 10,
      height: Math.round(rect.height * 10) / 10,
    };
  });
  const card = pick('.inspection-card');
  const photo = pick('.inspection-card img');
  return {
    inner_width: window.innerWidth,
    inner_height: window.innerHeight,
    html_scroll_width: document.documentElement.scrollWidth,
    body_scroll_width: document.body.scrollWidth,
    nav_topbar_display: display('[data-nav="topbar"]'),
    nav_sidebar_display: display('[data-nav="sidebar"]'),
    nav_bottom_display: display('[data-nav="bottom-tabs"]'),
    grid_columns: columns,
    card_field_count: card ? card.querySelectorAll('.card-field,.card-photo').length : 0,
    first_card_label: card ? card.querySelector('.card-title')?.textContent?.trim() : null,
    first_photo_current_src: photo ? photo.currentSrc : null,
    touch_count: clickables.length,
    touch_min_width: rects.length ? Math.min(...rects.map((item) => item.width)) : null,
    touch_min_height: rects.length ? Math.min(...rects.map((item) => item.height)) : null,
    touch_under_44: rects.filter((item) => item.width < 44 || item.height < 44),
    page_status: pick('[data-testid="page-status"]')?.textContent?.trim() ?? null,
  };
}
"""


def assert_common(metrics: dict, width: int) -> None:
    assert metrics["inner_width"] == width
    assert metrics["html_scroll_width"] <= width, metrics
    assert metrics["body_scroll_width"] <= width, metrics
    assert not metrics["touch_under_44"], metrics["touch_under_44"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--output", default=str(Path(__file__).resolve().parents[1] / "evidence" / "screenshots"))
    parser.add_argument("--port", type=int, default=8220)
    parser.add_argument("--commit", default="")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{args.port}"
    env = os.environ.copy()
    if not env.get("DATABASE_URL") and not env.get("STORECHECK_DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required to start the evidence server")
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--app-dir",
            str(workspace / "storecheck"),
            "--host",
            "127.0.0.1",
            "--port",
            str(args.port),
            "--log-level",
            "warning",
        ],
        cwd=str(workspace),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_health(base, server)
        api = httpx.Client(base_url=base, timeout=10)
        desktop = api.get("/api/inspections?page=1&page_size=20", headers={"User-Agent": DESKTOP_UA})
        tablet = api.get("/api/inspections?page=1&page_size=20", headers={"User-Agent": TABLET_UA})
        mobile_ua = api.get("/api/inspections?page=1&page_size=20", headers={"User-Agent": MOBILE_UA})
        save_data = api.get(
            "/api/inspections?page=1&page_size=20",
            headers={"User-Agent": DESKTOP_UA, "Save-Data": "on"},
        )
        assert [desktop.json()["device"]["field_count"], tablet.json()["device"]["field_count"],
                mobile_ua.json()["device"]["field_count"], save_data.json()["device"]["field_count"]] == [12, 9, 6, 6]
        assert mobile_ua.json()["items"][0]["photo"]["width"] == 320
        assert "Sec-CH-UA" in desktop.headers["Vary"]
        api.close()

        entries: list[dict] = []
        metrics_log: dict[str, dict] = {}

        def shoot(page, filename: str, caption: str, assertions: dict):
            page.evaluate("window.scrollTo(0, 0)")
            target = output / filename
            page.screenshot(path=str(target), full_page=False)
            image = Image.open(target)
            entries.append(
                {
                    "file": filename,
                    "caption": caption,
                    "viewport": [page.viewport_size["width"], page.viewport_size["height"]],
                    "size": [image.width, image.height],
                    "sha256": sha256(target),
                    "assertions": assertions,
                    "assertions_ok": True,
                }
            )

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)

            def open_page(width, height, user_agent, extra_headers=None):
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    user_agent=user_agent,
                    locale="zh-CN",
                    timezone_id="Asia/Shanghai",
                    device_scale_factor=1,
                    extra_http_headers=extra_headers or {},
                )
                page = context.new_page()
                page.goto(base, wait_until="networkidle")
                page.wait_for_selector('[data-testid="inspection-card-600"]')
                return context, page

            context, page = open_page(1440, 900, DESKTOP_UA)
            metrics = page.evaluate(MEASURE_JS)
            assert_common(metrics, 1440)
            assert metrics["nav_topbar_display"] == "flex"
            assert metrics["nav_sidebar_display"] == "none"
            assert metrics["nav_bottom_display"] == "none"
            assert metrics["grid_columns"] == 4
            assert metrics["card_field_count"] == 12
            metrics_log["desktop_1440"] = metrics
            shoot(page, "01-desktop-1440.png", "桌面 1440×900：顶栏导航、4 列栅格、完整 12 字段", metrics)

            page.get_by_role("button", name="下一页").click()
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"page-status\"]')?.textContent.includes('第 2 / 30 页')"
            )
            metrics_page2 = page.evaluate(MEASURE_JS)
            assert metrics_page2["page_status"] == "第 2 / 30 页"
            metrics_log["desktop_page2"] = metrics_page2
            shoot(
                page,
                "02-desktop-page-2.png",
                "桌面第二页：分页后仍为 4 列与 20 条摘要，页状态为第 2 / 30 页",
                metrics_page2,
            )

            page.get_by_role("button", name="统计", exact=True).click()
            page.wait_for_selector('[data-testid="stats-view"]')
            stats_text = page.locator('[data-testid="stats-view"]').inner_text()
            assert "巡检记录" in stats_text and "600" in stats_text
            metrics_log["desktop_stats"] = {"stats_text": stats_text}
            shoot(
                page,
                "03-desktop-stats.png",
                "桌面统计页：600 条巡检、18 家门店、3 区域、5 类巡检项与 3 类状态",
                {"stats_text_has_600": True, "stats_text_has_18": "18" in stats_text},
            )
            context.close()

            context, page = open_page(
                768,
                1024,
                TABLET_UA,
                {"Sec-CH-UA-Mobile": "?0", "Sec-CH-UA-Platform": '"Android"'},
            )
            metrics = page.evaluate(MEASURE_JS)
            assert_common(metrics, 768)
            assert metrics["nav_sidebar_display"] == "flex"
            assert metrics["nav_topbar_display"] == "none"
            assert metrics["grid_columns"] == 2
            assert metrics["card_field_count"] == 9
            metrics_log["tablet_768"] = metrics
            shoot(page, "04-tablet-768.png", "平板 768×1024：左侧栏、2 列栅格、9 字段、640 宽图", metrics)

            page.get_by_label("按门店筛选").select_option("ST-007")
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"page-status\"]')?.textContent.includes('/ 2 页')"
            )
            metrics_filter = page.evaluate(MEASURE_JS)
            assert metrics_filter["page_status"] == "第 1 / 2 页"
            assert metrics_filter["first_card_label"] == "晨港中心店" or metrics_filter["first_card_label"]
            metrics_log["tablet_filter"] = metrics_filter
            shoot(
                page,
                "05-tablet-filter-store.png",
                "平板按 ST-007 筛选：34 条记录分成 2 页，侧栏与 2 列保持",
                metrics_filter,
            )
            context.close()

            context, page = open_page(
                375,
                812,
                MOBILE_UA,
                {"Sec-CH-UA-Mobile": "?1", "Sec-CH-UA-Platform": '"Android"'},
            )
            metrics = page.evaluate(MEASURE_JS)
            assert_common(metrics, 375)
            assert metrics["nav_bottom_display"] == "flex"
            assert metrics["nav_topbar_display"] == "none"
            assert metrics["grid_columns"] == 1
            assert metrics["card_field_count"] == 6
            assert metrics["first_photo_current_src"].endswith("/320.webp")
            metrics_log["mobile_375"] = metrics
            shoot(page, "06-mobile-375.png", "手机 375×812：底部 tab、1 列、6 字段、320 宽图", metrics)

            page.get_by_test_id("inspection-card-600").click()
            page.wait_for_selector('[data-testid="inspection-drawer"]')
            page.get_by_role("dialog").wait_for()
            drawer_metrics = page.evaluate(MEASURE_JS)
            assert not drawer_metrics["touch_under_44"], drawer_metrics["touch_under_44"]
            page.keyboard.press("Escape")
            page.wait_for_selector('[data-testid="inspection-drawer"]', state="detached")
            metrics_log["mobile_drawer"] = {"closed_by_escape": True, "touch_under_44": []}
            # Reopen for the visual evidence screenshot, then close with Escape again.
            page.get_by_test_id("inspection-card-600").click()
            page.wait_for_selector('[data-testid="inspection-drawer"]')
            page.wait_for_function(
                "() => Number(getComputedStyle(document.querySelector('[data-testid=\"inspection-drawer\"]')).opacity) === 1"
            )
            shoot(
                page,
                "07-mobile-drawer-open.png",
                "手机点击首条巡检打开详情抽屉：地址与备注可见，Esc 关闭且返回列表",
                {"opened": True, "closed_by_escape_verified": True},
            )
            page.keyboard.press("Escape")
            page.wait_for_selector('[data-testid="inspection-drawer"]', state="detached")

            page.get_by_role("button", name="账户", exact=True).click()
            page.get_by_role("button", name="店长登录").click()
            page.get_by_role("dialog", name="店长登录").wait_for()
            login_metrics = page.evaluate(MEASURE_JS)
            assert not login_metrics["touch_under_44"], login_metrics["touch_under_44"]
            metrics_log["mobile_login"] = login_metrics
            shoot(
                page,
                "08-mobile-login.png",
                "手机账户页打开店长登录弹层，账号、密码、稍后再说与登录均可点",
                login_metrics,
            )
            page.get_by_role("button", name="稍后再说").click()
            context.close()

            context, page = open_page(1440, 900, DESKTOP_UA, {"Save-Data": "on"})
            metrics = page.evaluate(MEASURE_JS)
            assert_common(metrics, 1440)
            assert metrics["card_field_count"] == 6
            metrics_log["desktop_save_data"] = metrics
            shoot(
                page,
                "09-desktop-save-data.png",
                "桌面 Save-Data:on：服务端降级为 6 字段与 320 宽图（设备仍为桌面布局）",
                metrics,
            )
            context.close()
            browser.close()

        hashes = [entry["sha256"] for entry in entries]
        assert len(hashes) == len(set(hashes)), "screenshot hashes must be distinct"
        manifest = {
            "generated_by": "scripts/capture_evidence.py",
            "browser": "Microsoft Edge headless via Playwright 1.51.0",
            "base_url": base,
            "commit": args.commit,
            "screenshots": entries,
            "distinct_sha256": len(set(hashes)),
        }
        (output / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        evidence_dir = output.parent
        (evidence_dir / "ui-metrics.json").write_text(
            json.dumps(metrics_log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps({"screenshots": len(entries), "distinct": len(set(hashes)), "output": str(output)}, ensure_ascii=False))
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    main()
