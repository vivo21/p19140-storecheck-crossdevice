import { useEffect } from "react";
import type { InspectionItem } from "../types";

interface Props {
  inspection: InspectionItem;
  onClose: () => void;
}

const STATUS_LABELS: Record<string, string> = {
  pending: "待巡检",
  in_progress: "巡检中",
  done: "已完成",
};

export default function InspectionDrawer({ inspection, onClose }: Props) {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  return (
    <div className="drawer-backdrop" data-testid="drawer-backdrop">
      <aside
        className="drawer-panel"
        role="dialog"
        aria-modal="true"
        aria-label="巡检详情"
        data-testid="inspection-drawer"
      >
        <div className="drawer-head">
          <div>
            <p className="eyebrow">巡检详情</p>
            <h2>{inspection.store_name}</h2>
          </div>
          <button type="button" className="icon-button" onClick={onClose} aria-label="关闭详情">
            关闭
          </button>
        </div>
        <dl className="drawer-facts">
          <div><dt>巡检码</dt><dd>{inspection.code ?? inspection.id}</dd></div>
          <div><dt>巡检项</dt><dd>{inspection.category}</dd></div>
          <div>
            <dt>状态</dt>
            <dd>{STATUS_LABELS[String(inspection.status)] ?? "未知状态"}</dd>
          </div>
          <div><dt>负责人</dt><dd>{inspection.assignee}</dd></div>
          <div><dt>门店地址</dt><dd>{inspection.store_address ?? "未提供"}</dd></div>
        </dl>
        <div className="drawer-note">
          <h3>现场备注</h3>
          <p>{inspection.notes || "暂无备注"}</p>
        </div>
      </aside>
    </div>
  );
}
