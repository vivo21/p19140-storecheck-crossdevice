import { readFileSync } from "node:fs";
import path from "node:path";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "@app/App";

const WEB_ROOT = process.env.STORECHECK_WEB_ROOT || process.cwd();
const cssText = readFileSync(path.join(WEB_ROOT, "src", "styles.css"), "utf8");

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

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.startsWith("/api/inspections?")) {
      return new Response(
        JSON.stringify({
          items: [item],
          pagination: { page: 1, page_size: 20, total: 600, pages: 30 },
          device: { tier: "full", field_count: 12, field_names: Object.keys(item) },
          filters: { store_id: null, category_id: null, status: null },
        }),
        { status: 200 },
      );
    }
    if (url === "/api/inspections/600") {
      return new Response(
        JSON.stringify({ ...item, notes: "已核对灭火器压力", store_address: "东岸片区临海路18号" }),
        { status: 200 },
      );
    }
    if (url === "/api/stores") {
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }
    return new Response(JSON.stringify({ detail: "not mocked" }), { status: 404 });
  });
}

beforeEach(() => {
  vi.stubGlobal("fetch", mockFetch());
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  // @ts-expect-error restoring the test-owned matchMedia shim
  delete window.matchMedia;
});

describe("抽屉与动效交互", () => {
  it("抽屉：点击记录打开，Escape 关闭", async () => {
    render(<App />);
    const card = await screen.findByTestId("inspection-card-600");
    fireEvent.click(card);
    const drawer = await screen.findByTestId("inspection-drawer");
    expect(drawer).toHaveAttribute("role", "dialog");
    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByTestId("inspection-drawer")).not.toBeInTheDocument();
    });
  });

  it("减少动效：prefers-reduced-motion 令根节点进入 reduced-motion", async () => {
    const original = window.matchMedia;
    window.matchMedia = vi.fn().mockImplementation((query: string) => ({
      matches: query === "(prefers-reduced-motion: reduce)",
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }));
    try {
      const { container } = render(<App />);
      await screen.findByTestId("inspection-card-600");
      expect(container.querySelector(".app-shell")?.className).toContain("reduced-motion");
      expect(cssText).toMatch(
        /\.reduced-motion[^\{]*\{[^}]*animation\s*:\s*none[^}]*transition\s*:\s*none/s,
      );
    } finally {
      window.matchMedia = original;
    }
  });
});
