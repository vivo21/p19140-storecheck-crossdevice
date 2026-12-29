#!/usr/bin/env node
// Deterministic StoreCheck seed generator. SEED is part of the public contract.
import { createHash } from "node:crypto";
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const SEED = 20261224;
const HERE = dirname(fileURLToPath(import.meta.url));
const OUTPUT = resolve(HERE, "../storecheck/app/seed_data.json");

function mulberry32(seed) {
  let value = seed >>> 0;
  return () => {
    value += 0x6d2b79f5;
    let t = value;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const random = mulberry32(SEED);
const pick = (items) => items[Math.floor(random() * items.length)];

const regions = [
  { id: "RG-01", name: "东岸片区" },
  { id: "RG-02", name: "南湾片区" },
  { id: "RG-03", name: "西岭片区" },
];

const storeStems = ["晨港", "青禾", "云帆", "栖木", "拾光", "望海", "松间", "晴川", "屿声"];
const storeSuffixes = ["中心店", "街角店", "社区店"];
const stores = [];
let storeIndex = 0;
for (let regionIndex = 0; regionIndex < regions.length; regionIndex += 1) {
  for (let localIndex = 0; localIndex < 6; localIndex += 1) {
    const stem = storeStems[(regionIndex * 3 + localIndex) % storeStems.length];
    const suffix = storeSuffixes[localIndex % storeSuffixes.length];
    stores.push({
      id: `ST-${String(storeIndex + 1).padStart(3, "0")}`,
      region_id: regions[regionIndex].id,
      name: `${stem}${suffix}`,
      address: `${regions[regionIndex].name}${["临海路", "榕荫街", "灯塔巷", "渡口道", "石阶街", "潮声路"][localIndex]}${18 + localIndex * 3}号`,
    });
    storeIndex += 1;
  }
}

const categories = [
  { id: "CT-01", name: "消防设施", asset: "fire" },
  { id: "CT-02", name: "冷链温控", asset: "cold" },
  { id: "CT-03", name: "货架陈列", asset: "shelf" },
  { id: "CT-04", name: "收银通道", asset: "checkout" },
  { id: "CT-05", name: "仓储安全", asset: "warehouse" },
];
const categoryTitles = {
  "CT-01": ["灭火器压力复核", "疏散指示检查", "消防通道巡查"],
  "CT-02": ["冷柜温度核验", "冷藏门封检查", "冷链记录抽查"],
  "CT-03": ["端架陈列复核", "价签一致性检查", "临期商品下架"],
  "CT-04": ["收银台票据检查", "自助通道巡检", "排队区标识复核"],
  "CT-05": ["后仓堆码检查", "货架稳固复核", "通道净宽测量"],
};
const assignees = ["林澄", "周舟", "沈禾", "顾安", "许洲", "陆遥"];
const statuses = ["pending", "in_progress", "done"];
const priorities = ["high", "normal", "low"];
const storeSequence = [34, 34, 33, 33, 33, 33];
const storeCursor = new Map(stores.map((store) => [store.id, 0]));

function nextStoreForRegion(regionId) {
  const regionStores = stores.filter((store) => store.region_id === regionId);
  for (const store of regionStores) {
    if ((storeCursor.get(store.id) ?? 0) < storeSequence[Number(store.id.slice(-3)) % 6]) {
      return store;
    }
  }
  return regionStores[regionStores.length - 1];
}

const baseTime = Date.parse("2026-11-01T00:00:00Z");
const inspections = [];
for (let index = 0; index < 600; index += 1) {
  const region = regions[Math.floor(index / 200)];
  const store = nextStoreForRegion(region.id);
  storeCursor.set(store.id, (storeCursor.get(store.id) ?? 0) + 1);
  const category = categories[index % categories.length];
  const status = statuses[index % statuses.length];
  const titleOptions = categoryTitles[category.id];
  const scheduled = new Date(baseTime + index * 90 * 60 * 1000);
  inspections.push({
    id: index + 1,
    code: `SC-${String(index + 1).padStart(4, "0")}`,
    store_id: store.id,
    category_id: category.id,
    title: titleOptions[Math.floor(random() * titleOptions.length)],
    status,
    priority: pick(priorities),
    assignee: assignees[index % assignees.length],
    scheduled_at: scheduled.toISOString().replace(".000Z", "Z"),
    score: status === "done" ? 70 + Math.floor(random() * 31) : 0,
    notes: index % 7 === 0 ? "现场已完成复核，等待店长确认。" : "",
  });
}

const dataset = {
  seed: SEED,
  generated_by: "scripts/seed.mjs",
  regions,
  stores,
  categories,
  inspections,
};
const text = JSON.stringify(dataset);
writeFileSync(OUTPUT, `${JSON.stringify(dataset, null, 2)}\n`, "utf8");

const countBy = (items, key) =>
  items.reduce((acc, item) => {
    acc[item[key]] = (acc[item[key]] ?? 0) + 1;
    return acc;
  }, {});
console.log(`seed=${SEED}`);
console.log(`regions=${regions.length} stores=${stores.length} categories=${categories.length} inspections=${inspections.length}`);
console.log(`regions=${JSON.stringify(countBy(inspections, "store_id"))}`);
console.log(`status=${JSON.stringify(countBy(inspections, "status"))}`);
console.log(`categories=${JSON.stringify(countBy(inspections, "category_id"))}`);
console.log(`sha256=${createHash("sha256").update(text).digest("hex")}`);
