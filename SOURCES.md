# 来源、授权与第三方依赖

## 1. 原创声明与授权

本订单的题面、三轮 trajectory、StoreCheck 初始工程、参考解、替代解、25 例 verifier、seed 与媒体生成脚本、全部截图和证据，均为本次 ClawHunt 问题 19140 新写，未复制其他题目、其他 workspace、真实客户项目或第三方题包。

交付方授予平台方及买家使用、复制、改写、训练、评测、再分发本交付物的权利。代码与测试按根目录 `LICENSE`（MIT）提供；题面、文档、轨迹、合成数据与截图按 `LICENSE-DOCS`（CC BY 4.0）提供。第三方依赖保留各自许可证。

## 2. 全合成数据

- 生成器：`scripts/seed.mjs`，JavaScript `mulberry32(20261224)`，无系统时间、网络或随机设备输入。
- 规模：3 个区域（东岸片区、南湾片区、西岭片区）、18 家门店（`ST-001`…`ST-018`）、5 类巡检项（消防设施、冷链温控、货架陈列、收银通道、仓储安全）、600 条巡检记录（`SC-0001`…`SC-0600`）。
- 分布：每个区域 200 条；每个类别 120 条；`pending`/`in_progress`/`done` 各 200 条；单店 33–34 条。
- 门店名、地址、巡检标题、负责人（林澄、周舟、沈禾、顾安、许洲、陆遥）均为虚构。无真实手机号、身份证、客户名称、生产凭证或真实业务数据。
- 生成结果：`storecheck/app/seed_data.json`。运行时首次连接空库时由 `app/seed.py` 写入；表结构由 `migrations/001_storecheck.sql` 与 Alembic revision `0001_storecheck` 建立。
- 媒体：`storecheck/scripts/generate_media.py` 用 Pillow 11.3.0 生成 5 张 1440×1080 几何色块示意图（`fire`、`cold`、`shelf`、`checkout`、`warehouse`）；再派生 320×240、640×480、1080×810 的 WebP/JPEG 变体。全部为脚本合成，无照片、真实灯塔或第三方图标。
- 授权覆盖上述 AI 模型训练、评测、改写与再分发；详见 `LICENSE` 与 `LICENSE-DOCS`。

## 3. 依赖与许可证

实测版本见 `evidence/environment.txt`。Python 依赖由 `storecheck/requirements.txt` 锁定，前端依赖由 `storecheck/web/package-lock.json` 锁定。

| 组件 | 实测版本 | 许可证 | 用途 |
|---|---|---|---|
| FastAPI | 0.115.14 | MIT | HTTP API |
| Starlette | 0.46.2 | BSD-3-Clause | ASGI 路由与测试客户端 |
| Uvicorn | 0.35.0 | BSD-3-Clause | ASGI 服务器 |
| SQLAlchemy | 2.0.41 | MIT | ORM 与查询 |
| Alembic | 1.16.5 | MIT | 数据库迁移 |
| Pydantic | 2.11.7 | MIT | 请求校验 |
| psycopg | 3.2.9 | LGPL-3.0-only | PostgreSQL 驱动 |
| Pillow | 11.3.0 | HPND / MIT-CMU | 合成图片与变体 |
| pytest | 8.4.1 | MIT | 后端验收 |
| httpx | 0.28.1 | BSD-3-Clause | HTTP 证据脚本 |
| Playwright | 1.51.0 | Apache-2.0 | 真实 Edge 截图与布局读数 |
| React / React DOM | 18.3.1 | MIT | 前端界面 |
| Vite | 5.4.14 | MIT | 构建与开发服务器 |
| Vitest | 2.1.9 | MIT | 前端验收 |
| TypeScript | 5.7.2 | Apache-2.0 | 类型检查 |
| jsdom | 25.0.1 | MIT | jsdom 测试环境 |
| @testing-library/react | 16.1.0 | MIT | 组件交互 |
| @vitejs/plugin-react | 4.3.4 | MIT | Vite React 插件 |

许可证原文与版权声明由各依赖包随包分发；本仓库不复制其源码。Pillow 在 PyPI 元数据中的 `License` 字段为 `MIT-CMU`，本项目按该实际许可证列示，写作 HPND / MIT-CMU。`psycopg` 的 LGPLv3 仅用于未修改的数据库驱动，运行时链接使用。

## 4. 离线依赖归档

- `offline/wheels/`：32 个未修改的上游 Python wheel，覆盖 `requirements.txt` 与 `requirements-dev.txt` 的完整传递依赖，供 Python 3.13.14 / Windows x86_64 离线安装。各包仍按上表对应许可证分发；wheel 内保留各自元数据与许可证文件。
- `offline/npm-cache/_cacache/`：由锁文件生成的 npm 内容缓存（370 个文件，约 19.7MB），仅含 `package-lock.json` 所需的 185 个 npm 包版本，供 `npm ci --offline` 使用。第三方包按各自 `package.json` 中的许可证分发。
- `offline/bootstrap.sh`：只调用 `pip --no-index --find-links` 与 `npm ci --offline`，不访问 PyPI、npm registry、CDN 或其他网络端点。Playwright 使用宿主机已安装的 Microsoft Edge，不下载浏览器二进制。
- 以上归档不包含 StoreCheck 的参考解或隐藏测试；仅包含第三方依赖分发包及安装脚本。

## 5. 明确排除

真实门店照片、真实客户或员工数据、有效生产凭证、消息推送通道、CDN 与域名证书不在本次范围。演示登录口令 `duty_manager` / `storecheck-demo` 是本地合成值，不是生产凭证。
