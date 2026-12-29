import { FormEvent, useEffect, useMemo, useState } from "react";
import { getInspection, getInspections, getStats, getStores, login, readToken, writeToken } from "./api";
import InspectionDrawer from "./components/InspectionDrawer";
import type {
  InspectionItem,
  InspectionPage,
  Manager,
  StatsResponse,
  StoreOption,
} from "./types";

const FIELD_LABELS: Record<string, string> = {
  id: "编号",
  code: "巡检码",
  store_id: "门店编码",
  store_name: "门店",
  region: "区域",
  category: "巡检项",
  title: "巡项名称",
  status: "状态",
  priority: "优先级",
  assignee: "负责人",
  scheduled_at: "计划时间",
  score: "评分",
  photo: "现场图",
};

const STATUS_LABELS: Record<string, string> = {
  pending: "待巡检",
  in_progress: "巡检中",
  done: "已完成",
};

const PRIORITY_LABELS: Record<string, string> = {
  high: "加急",
  normal: "常规",
  low: "低优先",
};

const VIEW_LABELS: Record<string, string> = {
  inspections: "巡检记录",
  stats: "统计",
  account: "账户",
};

function formatTime(value: unknown): string {
  if (typeof value !== "string") return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

function displayValue(key: string, value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (key === "status") return STATUS_LABELS[String(value)] ?? String(value);
  if (key === "priority") return PRIORITY_LABELS[String(value)] ?? String(value);
  if (key === "scheduled_at") return formatTime(value);
  return String(value);
}

function StatsPanel({ storeId }: { storeId: string }) {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    getStats(storeId)
      .then((payload) => {
        if (active) setStats(payload);
      })
      .catch(() => {
        if (active) setError("统计暂时无法读取");
      });
    return () => {
      active = false;
    };
  }, [storeId]);
  if (error) return <p className="error-text">{error}</p>;
  if (!stats) return <p className="state-text">正在汇总巡检数据…</p>;
  return (
    <section className="stats-view" data-testid="stats-view">
      <div className="section-title">
        <p className="eyebrow">运营概览</p>
        <h1>巡检统计</h1>
      </div>
      <div className="stats-cards">
        <article><span>巡检记录</span><strong>{stats.total}</strong></article>
        <article><span>覆盖门店</span><strong>{stats.store_count}</strong></article>
        {stats.by_region.map((row) => (
          <article key={row.name}><span>{row.name}</span><strong>{row.count}</strong></article>
        ))}
      </div>
      <div className="stats-columns">
        <section>
          <h2>按巡检项</h2>
          {stats.by_category.map((row) => (
            <div className="bar-row" key={row.name}>
              <span>{row.name}</span><div><i style={{ width: `${(row.count / Math.max(stats.total, 1)) * 100}%` }} /></div><b>{row.count}</b>
            </div>
          ))}
        </section>
        <section>
          <h2>按状态</h2>
          {stats.by_status.map((row) => (
            <div className="bar-row" key={row.status}>
              <span>{STATUS_LABELS[row.status] ?? row.status}</span><div><i style={{ width: `${(row.count / Math.max(stats.total, 1)) * 100}%` }} /></div><b>{row.count}</b>
            </div>
          ))}
        </section>
      </div>
    </section>
  );
}

export default function App() {
  const [activeView, setActiveView] = useState("inspections");
  const [pageData, setPageData] = useState<InspectionPage | null>(null);
  const [stores, setStores] = useState<StoreOption[]>([]);
  const [page, setPage] = useState(1);
  const [storeId, setStoreId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<InspectionItem | null>(null);
  const [token, setToken] = useState<string | null>(() => readToken());
  const [manager, setManager] = useState<Manager | null>(null);
  const [loginOpen, setLoginOpen] = useState(false);
  const [username, setUsername] = useState("duty_manager");
  const [password, setPassword] = useState("storecheck-demo");
  const [loginError, setLoginError] = useState("");

  useEffect(() => {
    getStores().then(setStores).catch(() => setStores([]));
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    getInspections({ page, pageSize: 20, storeId })
      .then((payload) => {
        if (active) setPageData(payload);
      })
      .catch(() => {
        if (active) setError("巡检记录暂时无法读取");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [page, storeId]);

  const items = pageData?.items ?? [];
  const pagination = pageData?.pagination;
  const fieldNames = useMemo(
    () => pageData?.device.field_names ?? Object.keys(FIELD_LABELS).slice(0, 12),
    [pageData],
  );

  async function openInspection(item: InspectionItem) {
    try {
      setSelected(await getInspection(item.id));
    } catch {
      setSelected(item);
    }
  }

  async function onLogin(event: FormEvent) {
    event.preventDefault();
    setLoginError("");
    try {
      const result = await login(username, password);
      writeToken(result.token);
      setToken(result.token);
      setManager(result.manager);
      setLoginOpen(false);
    } catch (loginFailure) {
      setLoginError(loginFailure instanceof Error ? loginFailure.message : "登录失败");
    }
  }

  return (
    <div className="app-shell" data-testid="app-shell">
      <header className="topbar" data-nav="topbar">
        <a className="brand" href="#top" aria-label="StoreCheck 首页">
          <span className="brand-mark">S</span>
          <span className="brand-copy"><strong>StoreCheck</strong><small>门店巡检看板</small></span>
        </a>
        <nav className="topnav" aria-label="主导航">
          {Object.entries(VIEW_LABELS).map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={`nav-item${activeView === value ? " active" : ""}`}
              onClick={() => setActiveView(value)}
            >
              {label}
            </button>
          ))}
        </nav>
        <button type="button" className="account-button" onClick={() => setLoginOpen(true)}>
          {token ? manager?.name ?? "值班店长" : "店长登录"}
        </button>
      </header>

      <main className="main-area" id="top">
        {activeView === "inspections" ? (
          <>
            <section className="page-head">
              <div>
                <p className="eyebrow">今日巡护 · 18 家门店</p>
                <h1>门店巡检看板</h1>
                <p className="lede">从待巡检到复核完成，按门店与班次集中查看。</p>
              </div>
              <label className="store-filter">
                <span>按门店筛选</span>
                <select
                  aria-label="按门店筛选"
                  value={storeId}
                  onChange={(event) => {
                    setStoreId(event.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">全部门店</option>
                  {stores.map((store) => (
                    <option key={store.id} value={store.id}>{store.name}</option>
                  ))}
                </select>
              </label>
            </section>

            <section className="summary-strip" aria-label="巡检概览">
              <div><span>记录总数</span><strong>{pagination?.total ?? "—"}</strong></div>
              <div><span>当前页</span><strong>{pagination?.page ?? page}</strong></div>
              <div><span>每页条数</span><strong>{pagination?.page_size ?? 20}</strong></div>
            </section>

            {error ? <p className="error-text">{error}</p> : null}
            {loading ? <p className="state-text">正在读取巡检记录…</p> : null}

            <section className="inspection-grid" data-testid="inspection-grid" aria-label="巡检记录">
              {items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="inspection-card"
                  data-testid={`inspection-card-${item.id}`}
                  onClick={() => openInspection(item)}
                >
                  <span className="card-topline">
                    <span>{item.code ?? `SC-${String(item.id).padStart(4, "0")}`}</span>
                    <span className={`status-dot status-${item.status}`}>{displayValue("status", item.status)}</span>
                  </span>
                  <span className="card-title">{item.store_name}</span>
                  <span className="card-category">{item.category}</span>
                  <span className="card-fields">
                    {fieldNames.map((key) =>
                      key === "photo" ? (
                        <span className="card-photo" key={key}>
                          <img
                            src={typeof item.photo === "string" ? item.photo : undefined}
                            alt={`${item.store_name} ${item.category}巡检示意图`}
                            loading="lazy"
                          />
                        </span>
                      ) : (
                        <span className="card-field" key={key}>
                          <small>{FIELD_LABELS[key] ?? key}</small>
                          <b>{displayValue(key, item[key])}</b>
                        </span>
                      ),
                    )}
                  </span>
                </button>
              ))}
            </section>

            <footer className="pager" aria-label="分页">
              <button type="button" className="pager-button" disabled={page <= 1} onClick={() => setPage((current) => Math.max(1, current - 1))}>
                上一页
              </button>
              <span data-testid="page-status">第 {pagination?.page ?? page} / {pagination?.pages ?? 1} 页</span>
              <button type="button" className="pager-button" disabled={!pagination || page >= pagination.pages} onClick={() => setPage((current) => current + 1)}>
                下一页
              </button>
            </footer>
          </>
        ) : null}

        {activeView === "stats" ? <StatsPanel storeId={storeId} /> : null}

        {activeView === "account" ? (
          <section className="account-view" data-testid="account-view">
            <p className="eyebrow">值班身份</p>
            <h1>{token ? manager?.name ?? "值班店长" : "尚未登录"}</h1>
            <p>{token ? "当前设备已登录，可提交新的巡检记录。" : "登录后可在现场提交巡检，并在桌面端查看同一份记录。"}</p>
            <button type="button" className="primary-button" onClick={() => setLoginOpen(true)}>
              {token ? "切换值班账号" : "店长登录"}
            </button>
          </section>
        ) : null}
      </main>

      {selected ? <InspectionDrawer inspection={selected} onClose={() => setSelected(null)} /> : null}

      {loginOpen ? (
        <div className="drawer-backdrop">
          <form className="login-panel" role="dialog" aria-modal="true" aria-label="店长登录" onSubmit={onLogin}>
            <p className="eyebrow">值班身份</p>
            <h2>店长登录</h2>
            <label>
              <span>账号</span>
              <input aria-label="账号" value={username} onChange={(event) => setUsername(event.target.value)} />
            </label>
            <label>
              <span>密码</span>
              <input aria-label="密码" type="password" value={password} onChange={(event) => setPassword(event.target.value)} />
            </label>
            {loginError ? <p className="error-text">{loginError}</p> : null}
            <div className="login-actions">
              <button type="button" className="secondary-button" onClick={() => setLoginOpen(false)}>稍后再说</button>
              <button type="submit" className="primary-button">登录</button>
            </div>
          </form>
        </div>
      ) : null}
    </div>
  );
}
