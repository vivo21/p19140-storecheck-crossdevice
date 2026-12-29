import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";

const listPayload = {
  items: [
    {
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
      photo: "/api/media/fire/1080.webp",
    },
  ],
  pagination: { page: 1, page_size: 20, total: 600, pages: 30 },
  device: {
    tier: "full",
    field_count: 12,
    field_names: [
      "id", "code", "store_id", "store_name", "region", "category",
      "status", "priority", "assignee", "scheduled_at", "score", "photo",
    ],
  },
  filters: { store_id: null, category_id: null, status: null },
};

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.startsWith("/api/inspections?")) {
      return new Response(JSON.stringify(listPayload), { status: 200 });
    }
    if (url === "/api/stores") {
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }
    return new Response(JSON.stringify({ detail: "not mocked" }), { status: 404 });
  });
}

describe("StoreCheck 基础界面", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", mockFetch());
  });

  it("展示巡检看板与第一页记录", async () => {
    render(<App />);
    expect(await screen.findByRole("heading", { name: "门店巡检看板" })).toBeInTheDocument();
    expect(await screen.findByTestId("inspection-card-600")).toBeInTheDocument();
    expect(screen.getByText("第 1 / 30 页")).toBeInTheDocument();
  });
});
