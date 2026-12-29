import { FormEvent, useEffect, useState } from "react";
import { getInspection, getInspections, getStats, getStores, login, readToken, writeToken } from "./api";
import InspectionDrawer from "./components/InspectionDrawer";
import InspectionGrid from "./components/InspectionGrid";
import LoginPanel from "./components/LoginPanel";
import Navbar from "./components/Navbar";
import { useReducedMotion } from "./hooks/useReducedMotion";
import type {
  InspectionItem,
  InspectionPage,
  Manager,
  StatsResponse,
  StoreOption,
} from "./types";

const STATUS_LABELS: Record<string, string> = {
  pending: "待巡检",
  in_progress: "巡检中",
  done: "已完成",
};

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
              <span>{row.name}</span>
              <div><i style={{ width: `${(row.count / Math.max(stats.total, 1)) * 100}%` }} /></div>
              <b>{row.count}</b>
            </div>
          ))}
        </section>
        <section>
          <h2>按状态</h2>
          {stats.by_status.map((row) => (
            <div className="bar-row" key={row.status}>
              <span>{STATUS_LABELS[row.status] ?? row.status}</span>
              <div><i style={{ width: `${(row.count / Math.max(stats.total, 1)) * 100}%` }} /></div>
              <b>{row.count}</b>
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
  const reducedMotion = useReducedMotion();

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
  const fieldNames = pageData?.device.field_names ?? [];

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
    <div className="layout-root">
      <div
        className={`app-shell${reducedMotion ? " reduced-motion" : ""}`}
        data-testid="app-shell"
      >
      <Navbar
        activeView={activeView}
        onSelect={setActiveView}
        token={token}
        manager={manager}
        onLogin={() => setLoginOpen(true)}
      />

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

            <InspectionGrid items={items} fieldNames={fieldNames} onOpen={openInspection} />

            <footer className="pager" aria-label="分页">
              <button
                type="button"
                className="pager-button"
                disabled={page <= 1}
                onClick={() => setPage((current) => Math.max(1, current - 1))}
              >
                上一页
              </button>
              <span data-testid="page-status">
                第 {pagination?.page ?? page} / {pagination?.pages ?? 1} 页
              </span>
              <button
                type="button"
                className="pager-button"
                disabled={!pagination || page >= pagination.pages}
                onClick={() => setPage((current) => current + 1)}
              >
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
            <p>
              {token
                ? "当前设备已登录，可提交新的巡检记录。"
                : "登录后可在现场提交巡检，并在桌面端查看同一份记录。"}
            </p>
            <button type="button" className="primary-button" onClick={() => setLoginOpen(true)}>
              {token ? "切换值班账号" : "店长登录"}
            </button>
          </section>
        ) : null}
      </main>

      {selected ? <InspectionDrawer inspection={selected} onClose={() => setSelected(null)} /> : null}

      {loginOpen ? (
        <LoginPanel
          username={username}
          password={password}
          error={loginError}
          onUsername={setUsername}
          onPassword={setPassword}
          onSubmit={onLogin}
          onClose={() => setLoginOpen(false)}
        />
      ) : null}
      </div>
    </div>
  );
}
