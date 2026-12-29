import { readFileSync } from "node:fs";
import path from "node:path";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import postcss, { AtRule, Rule } from "postcss";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@app/App";

const WEB_ROOT = process.env.STORECHECK_WEB_ROOT || process.cwd();
const cssText = readFileSync(path.join(WEB_ROOT, "src", "styles.css"), "utf8");
const cssRoot = postcss.parse(cssText);

const allRules: Rule[] = [];
cssRoot.walkRules((rule) => {
  allRules.push(rule);
});
const baseRules = allRules.filter((rule) => rule.parent?.type === "root");

const cssVars: Record<string, string> = {};
for (const rule of allRules) {
  if (!rule.selector.includes(":root")) continue;
  rule.walkDecls((decl) => {
    if (decl.prop.startsWith("--")) cssVars[decl.prop] = decl.value.trim();
  });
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
      // Pseudo-element or unsupported selector in jsdom: it cannot style this check.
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

function pxValue(value: string | undefined): number | null {
  if (!value) return null;
  const matched = resolveVars(value).match(/^(-?\d+(?:\.\d+)?)px$/);
  return matched ? Number(matched[1]) : null;
}

function declaredValue(element: Element, property: string, rules: Rule[]): string | undefined {
  let found: string | undefined;
  for (const rule of rules) {
    if (!ruleMatches(rule, element)) continue;
    rule.walkDecls(property, (decl) => {
      found = decl.value;
    });
  }
  return found;
}

function resolvedMinimumSize(element: Element, properties: string[]): number {
  const values = properties
    .map((property) => pxValue(declaredValue(element, property, baseRules)))
    .filter((value): value is number => value !== null);
  return values.length ? Math.max(...values) : 0;
}

function findAtRule(predicate: (params: string) => boolean): AtRule | undefined {
  let found: AtRule | undefined;
  cssRoot.walkAtRules((rule) => {
    if (!found && predicate(rule.params.replace(/\s+/g, " "))) found = rule;
  });
  return found;
}

function displayInBlock(element: Element, block: AtRule | undefined): string | undefined {
  if (!block) return undefined;
  let found: string | undefined;
  block.walkRules((rule) => {
    if (!ruleMatches(rule, element)) return;
    rule.walkDecls("display", (decl) => {
      found = resolveVars(decl.value).toLowerCase();
    });
  });
  return found;
}

function valueInBlock(element: Element, block: AtRule | undefined, property: string): string | undefined {
  if (!block) return undefined;
  let found: string | undefined;
  block.walkRules((rule) => {
    if (!ruleMatches(rule, element)) return;
    rule.walkDecls(property, (decl) => {
      found = resolveVars(decl.value);
    });
  });
  return found;
}

function columnCount(value: string | undefined): number | null {
  if (!value) return null;
  const normalized = resolveVars(value).toLowerCase().trim();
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
    if (declaredValue(current, "grid-template-columns", allRules)) return current;
    current = current.parentElement;
  }
  return null;
}

function hasRuleForTag(tag: string, property: string, valuePattern: RegExp): boolean {
  return allRules.some((rule) => {
    const mentionsTag = selectorList(rule).some((selector) =>
      new RegExp(`(^|[\\s,>+~])${tag}(?=$|[\\s,.:#\\[])`).test(selector.trim()),
    );
    if (!mentionsTag) return false;
    let matched = false;
    rule.walkDecls(property, (decl) => {
      if (valuePattern.test(resolveVars(decl.value))) matched = true;
    });
    return matched;
  });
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
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(bottom).not.toBeNull();
    expect(topbar).not.toBeNull();
    const mobile = findAtRule((params) => /max-width:\s*767px/.test(params));
    expect(mobile, "缺少 767px 断点").toBeTruthy();
    expect(displayInBlock(bottom as Element, mobile)).toBe("flex");
    expect(displayInBlock(topbar as Element, mobile)).toBe("none");
  });

  it("平板侧栏：768–1199px 显示侧栏并隐藏顶栏", async () => {
    const { container } = await renderReady();
    const sidebar = container.querySelector('[data-nav="sidebar"]');
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(sidebar).not.toBeNull();
    expect(topbar).not.toBeNull();
    const tablet = findAtRule(
      (params) => /min-width:\s*768px/.test(params) && /max-width:\s*1199px/.test(params),
    );
    expect(tablet, "缺少 768–1199px 断点").toBeTruthy();
    expect(displayInBlock(sidebar as Element, tablet)).toBe("flex");
    expect(displayInBlock(topbar as Element, tablet)).toBe("none");
  });

  it("桌面顶栏：主视图保留顶栏导航与三个入口", async () => {
    const { container } = await renderReady();
    const topbar = container.querySelector('[data-nav="topbar"]');
    expect(topbar).not.toBeNull();
    expect(topbar?.querySelectorAll(".nav-item").length).toBe(3);
    const baseDisplay = declaredValue(topbar as Element, "display", baseRules);
    expect(resolveVars(baseDisplay ?? "").toLowerCase()).toBe("flex");
    const desktop = findAtRule((params) => /min-width:\s*1200px/.test(params));
    if (desktop) expect(displayInBlock(topbar as Element, desktop)).toBe("flex");
  });

  it("栅格列数：手机 1 列、平板 2 列、桌面 4 列", async () => {
    await renderReady();
    const card = findCard() as Element;
    const grid = findGridAncestor(card);
    expect(grid, "未找到承载巡检卡片的栅格容器").not.toBeNull();
    const mobile = findAtRule((params) => /max-width:\s*767px/.test(params));
    const tablet = findAtRule(
      (params) => /min-width:\s*768px/.test(params) && /max-width:\s*1199px/.test(params),
    );
    const desktop = findAtRule((params) => /min-width:\s*1200px/.test(params));
    expect(columnCount(valueInBlock(grid as Element, mobile, "grid-template-columns"))).toBe(1);
    expect(columnCount(valueInBlock(grid as Element, tablet, "grid-template-columns"))).toBe(2);
    expect(columnCount(valueInBlock(grid as Element, desktop, "grid-template-columns"))).toBe(4);
  });

  it("无横向溢出：根节点与图片都有宽度约束", async () => {
    const { container } = await renderReady();
    expect(cssText).toMatch(/html\s*,\s*body\s*\{[^}]*overflow-x\s*:\s*(clip|hidden)/s);
    expect(cssText).toMatch(/html\s*,\s*body\s*\{[^}]*max-width\s*:\s*100%/s);
    const root = container.firstElementChild as Element;
    const rootMax = resolveVars(declaredValue(root, "max-width", baseRules) ?? "");
    const rootWidth = resolveVars(declaredValue(root, "width", baseRules) ?? "");
    expect(/100(%|vw)/.test(rootMax) || /100(%|vw)/.test(rootWidth)).toBe(true);
    expect(hasRuleForTag("img", "max-width", /100(%|vw)/)).toBe(true);
  });

  it("触控目标：按实际声明解析后最小宽高不低于 44px（44/48 等均可）", async () => {
    const { container } = await renderReady();
    for (const button of screen.getAllByRole("button")) {
      expect(resolvedMinimumSize(button, ["min-height", "height"])).toBeGreaterThanOrEqual(44);
    }
    const storeSelect = screen.getByLabelText("按门店筛选");
    expect(resolvedMinimumSize(storeSelect, ["min-height", "height"])).toBeGreaterThanOrEqual(44);

    fireEvent.click(screen.getByRole("button", { name: "店长登录" }));
    const login = await screen.findByRole("dialog", { name: "店长登录" });
    for (const input of within(login).getAllByLabelText(/账号|密码/)) {
      expect(resolvedMinimumSize(input, ["min-height", "height"])).toBeGreaterThanOrEqual(44);
    }
    for (const button of within(login).getAllByRole("button")) {
      expect(resolvedMinimumSize(button, ["min-height", "height"])).toBeGreaterThanOrEqual(44);
    }
    fireEvent.click(within(login).getByRole("button", { name: "稍后再说" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog", { name: "店长登录" })).not.toBeInTheDocument();
    });

    fireEvent.click(findCard() as HTMLElement);
    const drawer = await screen.findByRole("dialog", { name: "巡检详情" });
    const close = within(drawer).getByRole("button", { name: "关闭详情" });
    expect(resolvedMinimumSize(close, ["min-height", "height"])).toBeGreaterThanOrEqual(44);
    expect(resolvedMinimumSize(close, ["min-width", "width"])).toBeGreaterThanOrEqual(44);
  });
});
