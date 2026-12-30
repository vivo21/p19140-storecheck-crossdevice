import { execFileSync } from "node:child_process";
import path from "node:path";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@app/App";

const WEB_ROOT = process.env.STORECHECK_WEB_ROOT || process.cwd();

interface NavState {
  exists: boolean;
  display: string | null;
  visible: boolean;
}

interface BrowserProfile {
  unavailable?: boolean;
  error?: string;
  inner_width: number;
  scroll_width: number;
  body_scroll_width: number;
  nav: Record<string, NavState>;
  grid_columns: number;
  card_field_count: number;
  first_image_src: string | null;
  interactive_count: number;
  min_width: number | null;
  min_height: number | null;
  under44: { label: string; width: number; height: number }[];
}

interface BrowserMetrics {
  profiles: Record<string, BrowserProfile>;
  states: Record<string, BrowserProfile>;
}

let browserMetricsCache: BrowserMetrics | null = null;

function browserMetrics(): BrowserMetrics {
  if (browserMetricsCache) return browserMetricsCache;
  const repoRoot = path.resolve(WEB_ROOT, "..", "..");
  const probe = path.join(repoRoot, "verifier", "browser_probe.py");
  const python = process.env.STORECHECK_PYTHON || "python";
  const stdout = execFileSync(python, [probe], {
    cwd: repoRoot,
    env: process.env,
    encoding: "utf-8",
    timeout: 180000,
    maxBuffer: 20 * 1024 * 1024,
  });
  browserMetricsCache = JSON.parse(stdout.trim()) as BrowserMetrics;
  return browserMetricsCache;
}

const photo = {
  asset: "fire",
  alt: "消防设施巡检示意",
  width: 1080,
  url: "/api/media/fire/1080.webp",
  jpeg: "/api/media/fire/1080.jpeg",
  srcset:
    "/api/media/fire/320.webp 320w, /api/media/fire/640.webp 640w, /api/media/fire/1080.webp 1080w",
  sizes: "(min-width: 1200px) 25vw, (min-width: 768px) 50vw, 100vw",
};

const item = {
  id: 600,
  code: "SC-0600",
  store_id: "ST-001",
  store_name: "云帆社区店",
  region: "西岭片区",
  category: "仓储安全",
  status: "pending",
  priority: "normal",
  assignee: "林澄",
  scheduled_at: "2026-12-18T02:30:00Z",
  score: 0,
  photo,
};

const listPayload = {
  items: [item],
  pagination: { page: 1, page_size: 20, total: 600, pages: 30 },
  device: {
    tier: "full",
    field_count: 12,
    field_names: Object.keys(item),
  },
  filters: { store_id: null, category_id: null, status: null },
};

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.startsWith("/api/inspections?")) {
      return new Response(JSON.stringify(listPayload), { status: 200 });
    }
    if (url === "/api/inspections/600") {
      return new Response(
        JSON.stringify({ ...item, notes: "", store_address: "西岭片区潮声路33号" }),
        { status: 200 },
      );
    }
    if (url === "/api/stores") {
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }
    if (url.startsWith("/api/stats")) {
      return new Response(
        JSON.stringify({
          total: 600,
          store_count: 18,
          by_region: [
            { name: "东岸片区", count: 200 },
            { name: "南湾片区", count: 200 },
            { name: "西岭片区", count: 200 },
          ],
          by_category: [
            { name: "消防设施", count: 120 },
            { name: "冷链温控", count: 120 },
            { name: "货架陈列", count: 120 },
            { name: "收银通道", count: 120 },
            { name: "仓储安全", count: 120 },
          ],
          by_status: [
            { status: "pending", count: 200 },
            { status: "in_progress", count: 200 },
            { status: "done", count: 200 },
          ],
        }),
        { status: 200 },
      );
    }
    return new Response(JSON.stringify({ detail: "not mocked" }), { status: 404 });
  });
}

function findCard(): HTMLElement | undefined {
  return screen
    .getAllByRole("button")
    .find((button) => (button.textContent ?? "").includes("云帆社区店"));
}

async function renderReady() {
  const result = render(<App />);
  await waitFor(() => {
    expect(findCard()).toBeTruthy();
  });
  return result;
}

beforeEach(() => {
  window.localStorage.clear();
  vi.stubGlobal("fetch", mockFetch());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("三档布局契约", () => {
  it("手机底栏：375px 断点显示底部 tab，隐藏顶栏", async () => {
    const { container } = await renderReady();
    const nav = browserMetrics().profiles.mobile.nav;
    expect(nav["bottom-tabs"]?.visible, "375px 底部 tab 应可见").toBe(true);
    expect(nav["topbar"]?.visible, "375px 顶栏应隐藏").toBe(false);
    expect(nav["sidebar"]?.visible, "375px 侧栏应隐藏").toBe(false);
    const bottom = container.querySelector('[data-nav="bottom-tabs"]');
    expect(bottom?.querySelectorAll(".nav-item").length).toBe(3);
  });

  it("平板侧栏：768–1199px 显示侧栏并隐藏顶栏", async () => {
    const { container } = await renderReady();
    const nav = browserMetrics().profiles.tablet.nav;
    expect(nav["sidebar"]?.visible, "768px 侧栏应可见").toBe(true);
    expect(nav["topbar"]?.visible, "768px 顶栏应隐藏").toBe(false);
    expect(nav["bottom-tabs"]?.visible, "768px 底部 tab 应隐藏").toBe(false);
    const sidebar = container.querySelector('[data-nav="sidebar"]');
    expect(sidebar?.querySelectorAll(".nav-item").length).toBe(3);
  });

  it("桌面顶栏：1440px 顶栏可见并保留三个入口", async () => {
    const { container } = await renderReady();
    const nav = browserMetrics().profiles.desktop.nav;
    expect(nav["topbar"]?.visible, "1440px 顶栏应可见").toBe(true);
    expect(nav["sidebar"]?.visible, "1440px 侧栏应隐藏").toBe(false);
    expect(nav["bottom-tabs"]?.visible, "1440px 底部 tab 应隐藏").toBe(false);
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(topbar?.querySelectorAll(".nav-item").length).toBe(3);
  });

  it("栅格、字段与手机图片：1/2/4 列、6/9/12 字段、手机 320 图", () => {
    const profiles = browserMetrics().profiles;
    expect(profiles.mobile?.grid_columns, "mobile").toBe(1);
    expect(profiles.tablet?.grid_columns, "tablet").toBe(2);
    expect(profiles.desktop?.grid_columns, "desktop").toBe(4);
    expect(profiles.mobile?.card_field_count, "mobile 卡片字段数").toBe(6);
    expect(profiles.tablet?.card_field_count, "tablet 卡片字段数").toBe(9);
    expect(profiles.desktop?.card_field_count, "desktop 卡片字段数").toBe(12);
    const mobileImage = profiles.mobile?.first_image_src;
    expect(mobileImage, "手机首图 currentSrc").toBeTruthy();
    const mobilePath = new URL(mobileImage as string, "http://localhost").pathname;
    expect(mobilePath.endsWith("/320.webp"), `手机首图应选 320 宽 WebP，实际 ${mobilePath}`).toBe(
      true,
    );
  });

  it(
    "无横向溢出：真实 Edge 三档 scrollWidth 不超过视口",
    async () => {
      const metrics = browserMetrics();
      for (const name of ["desktop", "tablet", "mobile"]) {
        const profile = metrics.profiles[name];
        expect(profile, `浏览器探针缺少 ${name}`).toBeTruthy();
        expect(profile.inner_width, name).toBeGreaterThan(0);
        expect(profile.scroll_width, name).toBeLessThanOrEqual(profile.inner_width);
        expect(profile.body_scroll_width, name).toBeLessThanOrEqual(profile.inner_width);
      }
    },
    180000,
  );

  it(
    "触控目标：真实 Edge 三档可视控件宽高均不低于 44px",
    async () => {
      const metrics = browserMetrics();
      for (const name of ["desktop", "tablet", "mobile"]) {
        const profile = metrics.profiles[name];
        expect(profile, `浏览器探针缺少 ${name}`).toBeTruthy();
        expect(profile.interactive_count, name).toBeGreaterThan(0);
        expect(profile.min_width, name).not.toBeNull();
        expect(profile.min_height, name).not.toBeNull();
        expect(profile.min_width as number, name).toBeGreaterThanOrEqual(44);
        expect(profile.min_height as number, name).toBeGreaterThanOrEqual(44);
        expect(profile.under44, name).toEqual([]);
      }
      expect(Object.keys(metrics.states ?? {}).sort(), "浏览器探针缺少登录/抽屉状态").toEqual([
        "drawer",
        "login",
      ]);
      for (const [name, profile] of Object.entries(metrics.states ?? {})) {
        expect(profile.unavailable, `${name} 状态不可达`).not.toBe(true);
        if (profile.unavailable) continue;
        expect(profile.interactive_count, name).toBeGreaterThan(0);
        expect(profile.min_width, name).not.toBeNull();
        expect(profile.min_height, name).not.toBeNull();
        expect(profile.min_width as number, name).toBeGreaterThanOrEqual(44);
        expect(profile.min_height as number, name).toBeGreaterThanOrEqual(44);
        expect(profile.under44, name).toEqual([]);
      }
    },
    180000,
  );
});
