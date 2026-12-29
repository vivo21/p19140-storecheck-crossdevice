export interface PageInfo {
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface DeviceInfo {
  tier: "lite" | "standard" | "full" | string;
  field_count: number;
  field_names: string[];
}

export interface InspectionPhoto {
  asset: string;
  alt: string;
  width: number;
  url: string;
  jpeg: string;
  srcset: string;
  sizes: string;
}

export interface InspectionItem {
  id: number;
  code?: string;
  store_id?: string;
  store_name?: string;
  region?: string;
  category?: string;
  status?: string;
  priority?: string;
  assignee?: string;
  scheduled_at?: string;
  score?: number;
  photo?: string | InspectionPhoto;
  title?: string;
  notes?: string;
  store_address?: string;
  [key: string]: unknown;
}

export interface InspectionPage {
  items: InspectionItem[];
  pagination: PageInfo;
  device: DeviceInfo;
  filters: {
    store_id: string | null;
    category_id: string | null;
    status: string | null;
  };
}

export interface StoreOption {
  id: string;
  name: string;
  address: string;
  region: string;
}

export interface StatsResponse {
  total: number;
  store_count: number;
  by_region: { name: string; count: number }[];
  by_category: { name: string; count: number }[];
  by_status: { status: string; count: number }[];
}

export interface Manager {
  username: string;
  name: string;
  store_id: string;
  role: string;
}
