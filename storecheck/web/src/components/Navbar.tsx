import type { Manager } from "../types";

const ENTRIES: [string, string][] = [
  ["inspections", "巡检"],
  ["stats", "统计"],
  ["account", "账户"],
];

interface Props {
  activeView: string;
  onSelect: (view: string) => void;
  token: string | null;
  manager: Manager | null;
  onLogin: () => void;
}

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <a className={`brand${compact ? " brand-compact" : ""}`} href="#top" aria-label="StoreCheck 首页">
      <span className="brand-mark">S</span>
      <span className="brand-copy">
        <strong>StoreCheck</strong>
        {compact ? null : <small>门店巡检看板</small>}
      </span>
    </a>
  );
}

export default function Navbar({ activeView, onSelect, token, manager, onLogin }: Props) {
  const items = ENTRIES.map(([value, label]) => (
    <button
      key={value}
      type="button"
      className={`nav-item${activeView === value ? " active" : ""}`}
      onClick={() => onSelect(value)}
    >
      {label}
    </button>
  ));

  return (
    <>
      <header className="desktop-bar" data-nav="topbar">
        <Brand />
        <nav className="topnav" aria-label="主导航">{items}</nav>
        <button type="button" className="account-button" onClick={onLogin}>
          {token ? manager?.name ?? "值班店长" : "店长登录"}
        </button>
      </header>

      <aside className="rail-nav" data-nav="sidebar" aria-label="侧栏导航">
        <Brand compact />
        <nav className="sidebar-nav" aria-label="主导航">{items}</nav>
      </aside>

      <nav className="tab-bar" data-nav="bottom-tabs" aria-label="底部导航">
        {items}
      </nav>
    </>
  );
}
