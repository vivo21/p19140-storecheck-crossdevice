import { readFileSync } from "node:fs";
import path from "node:path";
import { cleanup, render, screen } from "@testing-library/react";
import postcss, { AtRule, Root, Rule } from "postcss";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@app/App";

const WEB_ROOT = process.env.STORECHECK_WEB_ROOT || process.cwd();
const cssText = readFileSync(path.join(WEB_ROOT, "src", "styles.css"), "utf8");
const cssRoot = postcss.parse(cssText);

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
  store_name: "晨港中心店",
  region: "东岸片区",
  category: "消防设施",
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
      return new Response(JSON.stringify({ ...item, notes: "", store_address: "东岸片区临海路18号" }), {
        status: 200,
      });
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

async function renderReady() {
  const result = render(<App />);
  await screen.findByTestId("inspection-card-600");
  return result;
}

function findAtRule(
  predicate: (params: string) => boolean,
  root: Root = cssRoot,
): AtRule | undefined {
  let found: AtRule | undefined;
  root.walkAtRules((rule) => {
    if (!found && predicate(rule.params.replace(/\s+/g, " "))) found = rule;
  });
  return found;
}

function blockHas(
  atRule: AtRule | undefined,
  selectorPart: string,
  property: string,
  valuePart: string,
): boolean {
  if (!atRule) return false;
  let found = false;
  atRule.walkRules((rule: Rule) => {
    if (!rule.selector.includes(selectorPart)) return;
    rule.walkDecls(property, (decl) => {
      if (decl.value.replace(/\s+/g, " ").toLowerCase().includes(valuePart.toLowerCase())) {
        found = true;
      }
    });
  });
  return found;
}

function rootHas(selectorPart: string, property: string, valuePart: string): boolean {
  let found = false;
  cssRoot.walkRules((rule) => {
    if (!rule.selector.includes(selectorPart)) return;
    rule.walkDecls(property, (decl) => {
      if (decl.value.replace(/\s+/g, " ").toLowerCase().includes(valuePart.toLowerCase())) {
        found = true;
      }
    });
  });
  return found;
}

beforeEach(() => {
  vi.stubGlobal("fetch", mockFetch());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("三档布局契约", () => {
  it("手机底栏：375px 断点显示底部 tab，隐藏顶栏", async () => {
    const { container } = await renderReady();
    expect(container.querySelector('[data-nav="bottom-tabs"]')).not.toBeNull();
    const mobile = findAtRule((params) => /max-width:\s*767px/.test(params));
    expect(mobile, "缺少 767px 断点").toBeTruthy();
    expect(blockHas(mobile, ".bottom-tabs", "display", "flex")).toBe(true);
    expect(blockHas(mobile, ".topbar", "display", "none")).toBe(true);
  });

  it("平板侧栏：768–1199px 显示侧栏并隐藏顶栏", async () => {
    const { container } = await renderReady();
    expect(container.querySelector('[data-nav="sidebar"]')).not.toBeNull();
    const tablet = findAtRule(
      (params) => /min-width:\s*768px/.test(params) && /max-width:\s*1199px/.test(params),
    );
    expect(tablet, "缺少 768–1199px 断点").toBeTruthy();
    expect(blockHas(tablet, ".sidebar", "display", "flex")).toBe(true);
    expect(blockHas(tablet, ".topbar", "display", "none")).toBe(true);
  });

  it("桌面顶栏：主视图保留顶栏导航与三个入口", async () => {
    const { container } = await renderReady();
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(topbar).not.toBeNull();
    expect(topbar?.querySelectorAll(".nav-item").length).toBe(3);
  });

  it("栅格列数：手机 1 列、平板 2 列、桌面 4 列", async () => {
    await renderReady();
    const mobile = findAtRule((params) => /max-width:\s*767px/.test(params));
    const tablet = findAtRule(
      (params) => /min-width:\s*768px/.test(params) && /max-width:\s*1199px/.test(params),
    );
    const desktop = findAtRule((params) => /min-width:\s*1200px/.test(params));
    expect(blockHas(mobile, ".inspection-grid", "grid-template-columns", "1fr")).toBe(true);
    expect(blockHas(tablet, ".inspection-grid", "grid-template-columns", "repeat(2")).toBe(true);
    expect(blockHas(desktop, ".inspection-grid", "grid-template-columns", "repeat(4")).toBe(true);
  });

  it("无横向溢出：根节点与图片都有宽度约束", async () => {
    await renderReady();
    expect(cssText).toMatch(/html\s*,\s*body\s*\{[^}]*overflow-x\s*:\s*(clip|hidden)/s);
    expect(cssText).toMatch(/html\s*,\s*body\s*\{[^}]*max-width\s*:\s*100%/s);
    expect(rootHas("img", "max-width", "100%")).toBe(true);
    expect(rootHas(".app-shell", "max-width", "100%")).toBe(true);
  });

  it("触控目标：按钮、导航、输入与关闭控件至少 44px", async () => {
    await renderReady();
    expect(rootHas(":root", "--touch-target", "44px")).toBe(true);
    expect(rootHas("button", "min-height", "var(--touch-target)")).toBe(true);
    expect(rootHas(".nav-item", "min-height", "var(--touch-target)")).toBe(true);
    expect(rootHas(".icon-button", "min-width", "var(--touch-target)")).toBe(true);
  });
});
