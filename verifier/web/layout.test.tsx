import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import postcss, { Rule } from "postcss";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@app/App";

const WEB_ROOT = process.env.STORECHECK_WEB_ROOT || process.cwd();
const cssText = readFileSync(path.join(WEB_ROOT, "src", "styles.css"), "utf8");
const cssRoot = postcss.parse(cssText);

const allRules: Rule[] = [];
cssRoot.walkRules((rule) => {
  allRules.push(rule);
});

const cssVars: Record<string, string> = {};
for (const rule of allRules) {
  if (!rule.selector.includes(":root")) continue;
  rule.walkDecls((decl) => {
    if (decl.prop.startsWith("--")) cssVars[decl.prop] = decl.value.trim();
  });
}

interface BrowserProfile {
  unavailable?: boolean;
  error?: string;
  inner_width: number;
  scroll_width: number;
  body_scroll_width: number;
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

function selectorList(rule: Rule): string[] {
  const withSelectors = rule as Rule & { selectors?: string[] };
  return withSelectors.selectors ?? rule.selector.split(",");
}

function ruleMatches(rule: Rule, element: Element): boolean {
  for (const selector of selectorList(rule)) {
    try {
      if (element.matches(selector.trim())) return true;
    } catch {
      // Pseudo-elements or selectors jsdom cannot evaluate cannot style this check.
    }
  }
  return false;
}

function resolveVars(input: string): string {
  let value = input.trim();
  for (let index = 0; index < 6; index += 1) {
    let replaced = false;
    value = value.replace(
      /var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)/g,
      (_whole, name: string, fallback: string | undefined) => {
        replaced = true;
        return cssVars[name] ?? fallback ?? "";
      },
    );
    if (!replaced || !value.includes("var(")) break;
  }
  return value.trim();
}

function atRuleApplies(params: string, width: number): boolean {
  const normalized = params.replace(/\s+/g, " ");
  const minimums = [...normalized.matchAll(/min-width:\s*([0-9.]+)px/g)].map((match) =>
    Number(match[1]),
  );
  const maximums = [...normalized.matchAll(/max-width:\s*([0-9.]+)px/g)].map((match) =>
    Number(match[1]),
  );
  if (!minimums.length && !maximums.length) return false;
  return minimums.every((value) => width >= value) && maximums.every((value) => width <= value);
}

function valueAtWidth(element: Element, width: number, property: string): string | undefined {
  let value: string | undefined;
  const applyRule = (rule: Rule) => {
    if (!ruleMatches(rule, element)) return;
    rule.walkDecls(property, (decl) => {
      value = decl.value;
    });
  };
  for (const node of cssRoot.nodes) {
    if (node.type === "rule") {
      applyRule(node);
    } else if (
      node.type === "atrule" &&
      (node.name === "media" || node.name === "container") &&
      atRuleApplies(node.params, width)
    ) {
      node.walkRules((rule) => applyRule(rule));
    }
  }
  return value === undefined ? undefined : resolveVars(value).toLowerCase();
}

function columnCount(value: string | undefined): number | null {
  if (!value) return null;
  const normalized = value.toLowerCase().trim();
  const repeated = normalized.match(/^repeat\(\s*(\d+)\s*,/);
  if (repeated) return Number(repeated[1]);
  let depth = 0;
  let count = 0;
  let token = false;
  for (const char of normalized) {
    if (char === "(") depth += 1;
    if (char === ")") depth -= 1;
    if (/\s/.test(char) && depth === 0) {
      if (token) count += 1;
      token = false;
    } else {
      token = true;
    }
  }
  if (token) count += 1;
  return count;
}

function findCard(): HTMLElement | undefined {
  return screen
    .getAllByRole("button")
    .find((button) => (button.textContent ?? "").includes("云帆社区店"));
}

function findGridAncestor(card: Element): Element | null {
  let current = card.parentElement;
  while (current) {
    for (const rule of allRules) {
      if (!ruleMatches(rule, current)) continue;
      let declared = false;
      rule.walkDecls("grid-template-columns", () => {
        declared = true;
      });
      if (declared) return current;
    }
    current = current.parentElement;
  }
  return null;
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
    const bottom = container.querySelector('[data-nav="bottom-tabs"]');
    expect(bottom).not.toBeNull();
    const bottomDisplay = valueAtWidth(bottom as Element, 375, "display");
    expect(bottomDisplay, "375px 底部 tab 应可见").toBeTruthy();
    expect(bottomDisplay).not.toBe("none");
    const topbar = container.querySelector('[data-nav="topbar"]');
    if (topbar) expect(valueAtWidth(topbar, 375, "display")).toBe("none");
    const sidebar = container.querySelector('[data-nav="sidebar"]');
    if (sidebar) expect(valueAtWidth(sidebar, 375, "display")).toBe("none");
  });

  it("平板侧栏：768–1199px 显示侧栏并隐藏顶栏", async () => {
    const { container } = await renderReady();
    const sidebar = container.querySelector('[data-nav="sidebar"]');
    expect(sidebar).not.toBeNull();
    const sidebarDisplay = valueAtWidth(sidebar as Element, 768, "display");
    expect(sidebarDisplay, "768px 侧栏应可见").toBeTruthy();
    expect(sidebarDisplay).not.toBe("none");
    const topbar = container.querySelector('[data-nav="topbar"]');
    if (topbar) expect(valueAtWidth(topbar, 768, "display")).toBe("none");
    const bottom = container.querySelector('[data-nav="bottom-tabs"]');
    if (bottom) expect(valueAtWidth(bottom, 768, "display")).toBe("none");
  });

  it("桌面顶栏：1440px 顶栏可见并保留三个入口", async () => {
    const { container } = await renderReady();
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(topbar).not.toBeNull();
    const topbarDisplay = valueAtWidth(topbar as Element, 1440, "display");
    expect(topbarDisplay, "1440px 顶栏应可见").toBeTruthy();
    expect(topbarDisplay).not.toBe("none");
    expect(topbar?.querySelectorAll(".nav-item").length).toBe(3);
  });

  it("栅格列数：手机 1 列、平板 2 列、桌面 4 列", async () => {
    await renderReady();
    const card = findCard() as Element;
    const grid = findGridAncestor(card);
    expect(grid, "未找到承载巡检卡片的栅格容器").not.toBeNull();
    expect(columnCount(valueAtWidth(grid as Element, 375, "grid-template-columns"))).toBe(1);
    expect(columnCount(valueAtWidth(grid as Element, 768, "grid-template-columns"))).toBe(2);
    expect(columnCount(valueAtWidth(grid as Element, 1440, "grid-template-columns"))).toBe(4);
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
