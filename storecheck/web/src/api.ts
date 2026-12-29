import type { InspectionPage, Manager, StatsResponse, StoreOption } from "./types";

export const TOKEN_KEY = "storecheck_token";

export function readToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function writeToken(token: string | null): void {
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Storage may be unavailable in privacy modes; the in-memory token still works.
  }
}

async function request<T>(url: string, init: RequestInit = {}, token?: string | null): Promise<T> {
  const headers = new Headers(init.headers ?? {});
  if (!headers.has("Accept")) headers.set("Accept", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(url, { ...init, headers });
  if (!response.ok) {
    let detail = "请求失败";
    try {
      const payload = (await response.json()) as { detail?: string };
      detail = payload.detail ?? detail;
    } catch {
      // Keep the generic message when the body is not JSON.
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export function getInspections(input: {
  page: number;
  pageSize: number;
  storeId: string;
}): Promise<InspectionPage> {
  const query = new URLSearchParams({
    page: String(input.page),
    page_size: String(input.pageSize),
  });
  if (input.storeId) query.set("store_id", input.storeId);
  return request<InspectionPage>(`/api/inspections?${query.toString()}`);
}

export function getInspection(id: number): Promise<import("./types").InspectionItem> {
  return request<import("./types").InspectionItem>(`/api/inspections/${id}`);
}

export async function getStores(): Promise<StoreOption[]> {
  const payload = await request<{ items: StoreOption[] }>("/api/stores");
  return payload.items;
}

export function getStats(storeId = ""): Promise<StatsResponse> {
  return request<StatsResponse>(`/api/stats${storeId ? `?store_id=${encodeURIComponent(storeId)}` : ""}`);
}

export function login(username: string, password: string): Promise<{ token: string; manager: Manager }> {
  return request<{ token: string; manager: Manager }>("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
}

export function getMe(token: string): Promise<{ manager: Manager }> {
  return request<{ manager: Manager }>("/api/auth/me", {}, token);
}
