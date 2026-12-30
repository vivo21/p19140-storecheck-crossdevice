#!/usr/bin/env python3
"""Measure StoreCheck layout and touch boxes in real Edge for verifier tests."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
STORE_ROOT = ROOT / "storecheck"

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

PROFILES = {
    "desktop": {
        "viewport": {"width": 1440, "height": 900},
        "user_agent": DESKTOP_UA,
        "headers": {"Sec-CH-UA-Mobile": "?0", "Sec-CH-UA-Platform": '"Windows"'},
    },
    "tablet": {
        "viewport": {"width": 768, "height": 1024},
        "user_agent": TABLET_UA,
        "headers": {"Sec-CH-UA-Mobile": "?0", "Sec-CH-UA-Platform": '"Android"'},
    },
    "mobile": {
        "viewport": {"width": 375, "height": 812},
        "user_agent": MOBILE_UA,
        "headers": {"Sec-CH-UA-Mobile": "?1", "Sec-CH-UA-Platform": '"Android"'},
    },
}

MEASURE_JS = r"""
() => {
  const visible = (element) => {
    if (!element) return false;
    if (
      typeof element.checkVisibility === 'function' &&
      !element.checkVisibility({ checkVisibilityCSS: true })
    ) {
      return false;
    }
    const box = element.getBoundingClientRect();
    return box.width > 0 && box.height > 0;
  };
  const cardImage =
    document.querySelector('main [data-field="photo"] img') ||
    document.querySelector('main img');
  const card = cardImage ? cardImage.closest('button, [role="button"], a') : null;
  let grid = (card || cardImage) ? (card || cardImage).parentElement : null;
  let gridStyle = null;
  while (grid) {
    const style = getComputedStyle(grid);
    if (
      style.display.includes('grid') &&
      style.gridTemplateColumns &&
      style.gridTemplateColumns !== 'none'
    ) {
      gridStyle = style;
      break;
    }
    grid = grid.parentElement;
  }
  const nav = {};
  for (const name of ['topbar', 'sidebar', 'bottom-tabs']) {
    const element = document.querySelector(`[data-nav="${name}"]`);
    nav[name] = {
      exists: !!element,
      display: element ? getComputedStyle(element).display : null,
      visible: element ? visible(element) : false,
    };
  }
  const interactive = [...document.querySelectorAll('button,a,select,input,textarea,[role="button"]')]
    .filter(visible);
  const boxes = interactive.map((element) => {
    const box = element.getBoundingClientRect();
    return {
      label: (element.getAttribute('aria-label') || element.textContent || '').trim().slice(0, 30),
      width: Math.round(box.width * 10) / 10,
      height: Math.round(box.height * 10) / 10,
    };
  });
  const image = cardImage || (card ? card.querySelector('img') : null);
  return {
    inner_width: window.innerWidth,
    inner_height: window.innerHeight,
    scroll_width: document.documentElement.scrollWidth,
    body_scroll_width: document.body.scrollWidth,
    nav,
    grid_columns: gridStyle
      ? gridStyle.gridTemplateColumns.trim().split(/\s+/).filter((token) => token && token !== 'none').length
      : 0,
    card_field_count: card ? card.querySelectorAll('[data-field]').length : 0,
    first_image_src: image ? image.currentSrc : null,
    interactive_count: boxes.length,
    min_width: boxes.length ? Math.min(...boxes.map((item) => item.width)) : null,
    min_height: boxes.length ? Math.min(...boxes.map((item) => item.height)) : null,
    under44: boxes.filter((item) => item.width < 44 - 0.01 || item.height < 44 - 0.01),
  };
}
"""


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_health(base: str, server: subprocess.Popen) -> None:
    deadline = time.time() + 25
    while time.time() < deadline:
        if server.poll() is not None:
            raise RuntimeError("StoreCheck server exited before health check")
        try:
            if httpx.get(f"{base}/api/health", timeout=1.5).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError("StoreCheck server did not become healthy")


def main() -> None:
    if not (os.environ.get("DATABASE_URL") or os.environ.get("STORECHECK_DATABASE_URL")):
        raise SystemExit("DATABASE_URL is required for the browser probe")
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--app-dir",
            str(STORE_ROOT),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(ROOT),
        env=os.environ.copy(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_health(base, server)
        metrics: dict[str, dict] = {}
        states: dict[str, dict] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            for name, profile in PROFILES.items():
                context = browser.new_context(
                    viewport=profile["viewport"],
                    user_agent=profile["user_agent"],
                    extra_http_headers=profile["headers"],
                    locale="zh-CN",
                    device_scale_factor=1,
                )
                page = context.new_page()
                page.set_default_timeout(15000)
                page.goto(base, wait_until="networkidle", timeout=20000)
                page.wait_for_function(
                    "() => !!document.querySelector('main button')",
                    timeout=20000,
                )
                measurement = page.evaluate(MEASURE_JS)
                measurement["name"] = name
                metrics[name] = measurement
                if name == "mobile":
                    tab_nav = page.locator('[data-nav="bottom-tabs"] .nav-item')
                    try:
                        tab_nav.filter(has_text="账户").first.click()
                        page.locator('main button, main [role="button"], main a').filter(has_text="店长登录").first.click()
                        page.locator('[role="dialog"]').wait_for()
                        states["login"] = page.evaluate(MEASURE_JS)
                        page.locator('[role="dialog"] button, [role="dialog"] [role="button"], [role="dialog"] a').filter(has_text="稍后再说").first.click()
                        page.locator('[role="dialog"]').wait_for(state="detached")
                    except Exception as error:  # noqa: BLE001 - report state as unreachable
                        states["login"] = {
                            "name": "login",
                            "unavailable": True,
                            "error": f"{type(error).__name__}: {str(error)[:160]}",
                        }
                    try:
                        tab_nav.filter(has_text="巡检").first.click()
                        page.wait_for_function("() => !!document.querySelector('main img')")
                        page.locator('main button, main [role="button"], main a').filter(has=page.locator("img")).first.click()
                        page.locator('[role="dialog"]').wait_for()
                        states["drawer"] = page.evaluate(MEASURE_JS)
                        page.keyboard.press("Escape")
                        page.locator('[role="dialog"]').wait_for(state="detached")
                    except Exception as error:  # noqa: BLE001 - report state as unreachable
                        states["drawer"] = {
                            "name": "drawer",
                            "unavailable": True,
                            "error": f"{type(error).__name__}: {str(error)[:160]}",
                        }
                context.close()
            browser.close()
        print(json.dumps({"base_url": base, "profiles": metrics, "states": states}, ensure_ascii=False))
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    main()
