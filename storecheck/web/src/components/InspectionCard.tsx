import type { InspectionItem, InspectionPhoto } from "../types";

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

function isPhoto(value: unknown): value is InspectionPhoto {
  return typeof value === "object" && value !== null && "srcset" in value;
}

interface Props {
  inspection: InspectionItem;
  fieldNames: string[];
  onOpen: (item: InspectionItem) => void;
}

export default function InspectionCard({ inspection, fieldNames, onOpen }: Props) {
  const photo = inspection.photo;
  return (
    <button
      type="button"
      className="inspection-card"
      data-testid={`inspection-card-${inspection.id}`}
      onClick={() => onOpen(inspection)}
    >
      <span className="card-topline">
        <span>{inspection.code ?? `SC-${String(inspection.id).padStart(4, "0")}`}</span>
        <span className={`status-dot status-${inspection.status}`}>
          {displayValue("status", inspection.status)}
        </span>
      </span>
      <span className="card-title">{inspection.store_name}</span>
      <span className="card-category">{inspection.category}</span>
      <span className="card-fields">
        {fieldNames.map((key) =>
          key === "photo" ? (
            <span className="card-photo" key={key} data-field={key}>
              {isPhoto(photo) ? (
                <img
                  src={photo.url}
                  srcSet={photo.srcset}
                  sizes={photo.sizes}
                  alt={photo.alt}
                  loading="lazy"
                />
              ) : (
                <img
                  src={typeof photo === "string" ? photo : undefined}
                  alt={`${inspection.store_name} ${inspection.category}巡检示意图`}
                  loading="lazy"
                />
              )}
            </span>
          ) : (
            <span className="card-field" key={key} data-field={key}>
              <small>{FIELD_LABELS[key] ?? key}</small>
              <b>{displayValue(key, inspection[key])}</b>
            </span>
          ),
        )}
      </span>
    </button>
  );
}
