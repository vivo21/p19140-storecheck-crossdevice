#!/usr/bin/env python3
"""Measure StoreCheck layout and touch boxes in real Edge for verifier tests."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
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

READY_JS = r"""
() => {
  const loaded = (img) => {
    const src = img.currentSrc || img.src || '';
    return !!src && img.complete && img.naturalWidth > 0;
  };
  const marked = document.querySelectorAll('main [data-field]');
  const photo = document.querySelector('main [data-field="photo"] img');
  if (photo) return marked.length > 0 && loaded(photo);
  if (marked.length > 0) return false;
  const fallback = document.querySelector('main img');
  return (
    !!fallback &&
    !!fallback.closest('button, [role="button"], a') &&
    loaded(fallback)
  );
}
"""

DIALOG_READY_JS = r"""
(kind) => {
  const dialog = document.querySelector('[role="dialog"]');
  if (!dialog) return false;
  const style = getComputedStyle(dialog);
  if (
    style.display === 'none' ||
    style.visibility === 'hidden' ||
    Number(style.opacity) === 0
  ) {
    return false;
  }
  const box = dialog.getBoundingClientRect();
  if (box.width <= 0 || box.height <= 0) return false;
  if (typeof dialog.getAnimations === 'function') {
    const animations = dialog.getAnimations({ subtree: true });
    if (
      animations.some(
        (animation) =>
          animation.playState === 'running' || animation.playState === 'pending',
      )
    ) {
      return false;
    }
  }
  const controls = dialog.querySelectorAll(
    'button, a, input, select, textarea, [role="button"]',
  );
  if (controls.length === 0) return false;
  const text = dialog.innerText || '';
  if (kind === 'login') {
    return (
      dialog.querySelectorAll('input').length >= 2 &&
      text.includes('稍后再说') &&
      text.includes('登录')
    );
  }
  if (kind === 'drawer') {
    return (
      dialog.getAttribute('aria-label') === '巡检详情' &&
      !!dialog.querySelector('[aria-label="关闭详情"]') &&
      text.trim().length > 0
    );
  }
  return true;
}
"""

SLOW_FETCH_JS = r"""
((delayMs) => {
  const originalFetch = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const input = args[0];
    const url =
      typeof input === 'string'
        ? input
        : input && input.url
          ? input.url
          : String(input);
    if (url.includes('/api/inspections')) {
      await new Promise((resolve) => setTimeout(resolve, delayMs));
    }
    return originalFetch(...args);
  };
})(__DELAY__);
"""

SETTLE_JS = r"""
() => new Promise((resolve) =>
  requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))),
)
"""


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_health(base: str, server: subprocess.Popen, timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if server.poll() is not None:
            raise RuntimeError(
                f"StoreCheck server exited before health check (exit={server.returncode})"
            )
        try:
            if httpx.get(f"{base}/api/health", timeout=1.5).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError("StoreCheck server did not become healthy")


def start_server():
    attempts = max(1, int(os.environ.get("STORECHECK_PROBE_STARTUP_ATTEMPTS", "3")))
    health_timeout = float(os.environ.get("STORECHECK_PROBE_HEALTH_TIMEOUT", "40"))
    errors = []
    for attempt in range(1, attempts + 1):
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        log = tempfile.TemporaryFile(mode="w+b")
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
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_health(base, server, health_timeout)
            return base, server, log
        except Exception as error:  # noqa: BLE001 - retry transient startup failures
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
            log.flush()
            log.seek(0)
            tail = log.read().decode("utf-8", errors="replace")[-2000:]
            log.close()
            errors.append(
                f"attempt {attempt}/{attempts} port={port}: {error}; server output={tail}"
            )
            time.sleep(1)
    raise RuntimeError(
        "StoreCheck probe server failed to become healthy: " + " | ".join(errors)
    )


def wait_for_inspection_ready(page) -> None:
    page.wait_for_function(READY_JS, timeout=30000)
    page.evaluate(
        "() => (document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true)"
    )
    page.evaluate(SETTLE_JS)


def wait_for_dialog_ready(page, kind: str) -> None:
    page.wait_for_function(DIALOG_READY_JS, arg=kind, timeout=30000)
    page.evaluate(SETTLE_JS)


def main() -> None:
    if not (os.environ.get("DATABASE_URL") or os.environ.get("STORECHECK_DATABASE_URL")):
        raise SystemExit("DATABASE_URL is required for the browser probe")
    delay_ms = int(os.environ.get("STORECHECK_PROBE_DELAY_MS", "0"))
    base, server, server_log = start_server()
    try:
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
                page.set_default_timeout(30000)
                if delay_ms > 0:
                    page.add_init_script(
                        SLOW_FETCH_JS.replace("__DELAY__", str(delay_ms))
                    )
                page.goto(base, wait_until="networkidle", timeout=20000)
                wait_for_inspection_ready(page)
                measurement = page.evaluate(MEASURE_JS)
                measurement["name"] = name
                metrics[name] = measurement
                if name == "mobile":
                    tab_nav = page.locator('[data-nav="bottom-tabs"] .nav-item')
                    try:
                        tab_nav.filter(has_text="账户").first.click()
                        page.locator('main button, main [role="button"], main a').filter(has_text="店长登录").first.click()
                        wait_for_dialog_ready(page, "login")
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
                        wait_for_inspection_ready(page)
                        page.locator('main button, main [role="button"], main a').filter(has=page.locator("img")).first.click()
                        wait_for_dialog_ready(page, "drawer")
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
        server_log.close()


if __name__ == "__main__":
    main()
