# StoreCheck 门店巡检看板跨端适配题包

ClawHunt 问题 19140（中标 bid 120768）的完整交付。题目取自“门店巡检看板”跨端改造：桌面端 12 字段整包下发，窄屏横向溢出、导航变形、触控目标过小；要求改为服务端三档字段与图片宽度、前端三档布局与可达交互。

## 交付清单

| 路径 | 内容 |
|---|---|
| `TASK.md` | 做题者可见的任务说明、接口契约、验收口径 |
| `trajectory.md` | 3 轮过程轨迹：设备与裁剪、图片变体、三断点布局 |
| `storecheck/` | 初始工程（21 应用源文件），FastAPI 0.115 + SQLAlchemy 2 + Alembic + Pillow + React 18 + Vite |
| `migrations/001_storecheck.sql` | PostgreSQL 建表 SQL，Alembic 迁移直接执行此文件 |
| `solution/adapt.patch` | 参考解补丁（应用后 27 源文件） |
| `solution/alt.patch` | 第二正确实现补丁（DI 设备依赖 + 容器查询布局） |
| `solution/evasions/` | 三类规避实现补丁，另含固定渲染 12 字段与前端固定 1080 图片两个反例补丁 |
| `solution/compliance/` | 48px 重命名、3rem、padding-only、inline-style、min-height:0、mobile-first、range 语法与 rem 媒体查询合规回归补丁 |
| `scripts/seed.mjs` | 固定 `SEED=20261224` 的确定性生成器，生成 3 区域、18 门店、5 类、600 条记录 |
| `verifier/` | 5 个测试模块、25 个用例：设备 7 + 图片 5 + 布局交互 8 + 回归 5 |
| `offline/` | 自包含离线依赖：32 个 Python wheel、npm 离线缓存与 `bootstrap.sh` |
| `run.sh` / `verifier/run.sh` | 一键验收入口 |
| `SOURCES.md` | 素材来源、合成数据声明、依赖许可证 |
| `EVIDENCE.md` | 命令、期望、原始输出位置、测试行号与实测数字 |
| `MANIFEST.sha256` | 顶层文件哈希清单 |
| `verifier/MANIFEST.sha256` | 验收器文件哈希清单 |

## 快速验证

环境要求：PostgreSQL 17.6 在 `5433` 可连接；Python 3.13.14；Node.js 22.23.4；真实浏览器探针使用宿主机已安装的 Microsoft Edge，不下载浏览器二进制。仓库不保存数据库口令，`DATABASE_URL` 由使用方显式设置。

从仓库根目录离线安装依赖、构建前端，然后执行迁移和启动（不访问 PyPI/npm registry）：

```text
PYTHON=/path/to/python3.13.14 bash offline/bootstrap.sh
cd storecheck
.venv/Scripts/alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --port 8220
```

仓库根目录运行验收器：

```text
DATABASE_URL=<测试库连接串> bash verifier/run.sh
```

`verifier/run.sh` 先跑 17 个后端用例，再跑 8 个 Vitest 前端用例；总数为 25。其中导航三态、栅格 1/2/4、卡片 `[data-field]` 字段数 6/9/12、手机首图 `currentSrc` 为 320 宽、触控目标与横向溢出由 Vitest 调真实 Edge 测量实际渲染，不限定媒体查询语法或 CSS 声明写法；抽屉 Escape 与减少动效在 jsdom 中检查。每次前端验收默认通过页面脚本把 `/api/inspections` 请求延迟 1.2 秒（`STORECHECK_PROBE_DELAY_MS` 可覆盖），作为探针就绪等待的稳定性回归；探针会等待卡片字段、首图加载与弹层内容/动画完成，uvicorn 启动失败最多重试 3 次。当前参考补丁、替代补丁均为 25 passed，基线为 16 failed / 9 passed。

## 分支

- `review-p19140`：公开审查主分支，含基线工程、补丁、证据；不推送 `main`。
- `solution-ref`：参考实现，基于基线并合入 `solution/adapt.patch` 的内容。
- `alt-ref`：第二正确实现，使用 FastAPI 依赖做设备检测、容器查询做三档布局。
- `evade-1` / `evade-2` / `evade-3`：只隐藏字段、只认 UA、固定 1080 图片；另有 `solution/evasions/fixed-fields.patch`、`frontend-fixed-image.patch` 两个前端反例。
- `touch48-renamed`：48px 触控目标 + 重命名内部 DOM 钩子的合规变体；用于证明 verifier 不误杀不同正确实现。
- `solution/compliance/range-syntax.patch`、`rem-media.patch`：现代 CSS range 语法与 rem 媒体查询的合规变体补丁，均在当前 verifier 下 25/25。
- `solver-p19140`：仅含 `TASK.md`、初始 `storecheck/`、`migrations/`、`alembic.ini`、`scripts/seed.mjs` 与离线依赖 `offline/`；不含参考解、补丁、verifier 与证据，供做题者干净起跑。

`solution-ref`、`alt-ref`、`evade-*` 与 `touch48-renamed` 分支保留对应代码快照；最新离线依赖、修订后的 verifier 与证据以默认分支 `review-p19140` 为准，所有补丁均可应用到该分支基线。

## 冻结状态

历次独立审查发现的高优先缺陷（离线依赖缺失、静态 CSS 触控断言、mobile-first 顶栏误杀、媒体查询静态语法解析、前端字段数与手机 currentSrc 漏断言、浏览器探针加载竞态与启动稳定性）已修复并重新冻结，待下一轮独立 AI 审查；新增 3rem、padding-only、inline-style、min-height:0、mobile-first、range 语法与 rem 媒体查询合规回归补丁，以及固定 12 字段/前端固定 1080 图两个反例。订单 AC3 要求 verifier 由独立工程师设计复核，该人工签核仍在工作台人工复核交接中，未由 AI 冒充完成。未向平台提交 solution。
