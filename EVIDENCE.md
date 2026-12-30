# StoreCheck 交付证据

所有命令均在本仓库根目录或文中标明的目录执行；当前 verifier 的日志在 `evidence/compliance/`，环境、种子与早期快照在 `evidence/runs/`。命令中的数据库口令一律用 `<password>` 代替，仓库不保存该值。

## 1. 环境与版本

命令：`storecheck/.venv/Scripts/python.exe --version`、`node --version`、`psql ... "select version()"`、`pip show`、`package-lock.json`。完整实跑行见 `evidence/environment.txt`：

```text
python=3.13.14
node=v22.23.4
npm=10.9.9
postgres=PostgreSQL 17.6 on x86_64-windows, compiled by msvc-19.44.35213, 64-bit
fastapi=0.115.14
uvicorn=0.35.0
SQLAlchemy=2.0.41
alembic=1.16.5
pydantic=2.11.7
Pillow=11.3.0
pytest=8.4.1
httpx=0.28.1
psycopg=3.2.9
playwright=1.51.0
react=18.3.1
vite=5.4.14
vitest=2.1.9
typescript=5.7.2
jsdom=25.0.1
@testing-library/react=16.1.0
```

## 2. 交付物逐项对照

| 竞标 AC1 原条目 | 文件 | 验证 |
|---|---|---|
| TASK.md | `TASK.md` | 题面含接口、字段 6/9/12、图片、三断点、25 例与规避口径 |
| trajectory.md（3 轮） | `trajectory.md` | 三个二级章节分别覆盖设备裁剪、图片变体、三断点布局 |
| storecheck/ 初始 21 源文件 | `storecheck/app/**/*.py` 15 + `storecheck/web/src/**` 6 | 基线源文件计数命令输出 `source_count=21`；`evidence/runs/source-count.txt` |
| 参考解 27 源文件 | `solution/adapt.patch` | 补丁应用后计数 `source_count=27`；`evidence/runs/source-count-reference.txt` |
| migrations/001_storecheck.sql | `migrations/001_storecheck.sql` | Alembic revision `0001_storecheck` 执行该文件；`migrations/versions/0001_storecheck.py:24-28` |
| solution/adapt.patch | `solution/adapt.patch` | `git apply --check` 0；干净 worktree 应用后 25/25 |
| scripts/seed.mjs | `scripts/seed.mjs` | `node scripts/seed.mjs` 输出 `seed=20261224 ... inspections=600`；`evidence/runs/seed.txt` |
| verifier 5 个测试模块 25 例 | `verifier/test_device.py`、`test_media.py`、`test_regression.py`、`web/layout.test.tsx`、`web/interaction.test.tsx`；真实浏览器探针 `verifier/browser_probe.py` | 25 例：7+5+5+6+2；见 §5 |
| run.sh | `run.sh`、`verifier/run.sh` | Git Bash 实跑 exit 1（基线）、exit 0（参考/替代） |
| SOURCES.md | `SOURCES.md` | 版本、许可证、全合成数据与图片声明 |
| EVIDENCE.md | 本文件 | 命令、期望、输出、行号与实测数字 |
| MANIFEST.sha256 | `MANIFEST.sha256`、`verifier/MANIFEST.sha256` | `sha256sum -c` 全 OK，见 §8 |

## 3. 基线

命令：

```text
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck_verify bash verifier/run.sh
```

期望（竞标原文）：设备 7 例中 5 失败；图片 5 例全失败；布局交互 8 例中 6 失败；回归 5 例全过。

实际输出（`evidence/compliance/baseline.txt`；早期快照见 `evidence/runs/baseline-full.txt`）：

```text
=== backend verifier: 17 cases ===
10 failed, 7 passed, 1 warning in 0.31s
=== frontend verifier: 8 cases ===
 Test Files  2 failed (2)
      Tests  6 failed | 2 passed (8)
```

分项：设备 5 failed / 2 passed；图片 5 failed；回归 5 passed；布局 6 failed；交互 1 failed / 1 passed。合计 16 failed / 9 passed。

基线失败行号：

- 设备：`verifier/test_device.py:36`、`:45`、`:62`、`:73`、`:89`。
- 图片：`verifier/test_media.py:19`、`:29`、`:58`、`:69`、`:84`。
- 布局交互：`verifier/web/layout.test.tsx:162`、`:172`、`:192`、`:208`、`:223`，`interaction.test.tsx:95`。
- 回归通过：`verifier/test_regression.py:21`、`:37`、`:49`、`:63`、`:78`。

## 4. 参考解与替代解

干净 worktree 应用补丁后执行同一命令：

```text
git worktree add --detach <verify-adapt> review-p19140
git -C <verify-adapt> apply solution/adapt.patch
DATABASE_URL=... bash verifier/run.sh
```

参考解实际输出（`evidence/compliance/reference.txt`）：

```text
17 passed, 1 warning in 0.43s
 Test Files  2 passed (2)
      Tests  8 passed (8)
```

替代解 `solution/alt.patch` 用 `app/deps.py` 的 `get_device_profile` 依赖替代中间件，用 `.layout-root` 的 `@container` 替代 `@media`；实际输出（`evidence/compliance/alt.txt`）：

```text
17 passed, 1 warning in 0.40s
 Test Files  2 passed (2)
      Tests  8 passed (8)
```

等价性：`scripts/compare_implementations.py` 对 10 组查询 × 3 档请求逐一比较参考与替代的 JSON 与 `Vary`：

```text
{"comparisons": 30, "equal_count": 30, "all_equal": true}
```

逐组结果、请求 URL、字段数、两个响应 SHA-256 在 `evidence/equivalence.json`。

## 5. 25 例测试清单（行号）

### 设备与接口 7 例（`verifier/test_device.py`）

| 行 | 测试名 | 关键断言 |
|---|---|---|
| 36 | `test_mobile_user_agent_returns_lite_six_fields` | iPhone UA → `lite`、6 字段、photo 320 |
| 45 | `test_tablet_user_agent_returns_standard_nine_fields` | iPad UA → `standard`、9 字段、photo 640 |
| 54 | `test_desktop_user_agent_returns_full_twelve_fields` | 桌面 UA → `full`、12 字段 |
| 62 | `test_client_hint_takes_priority_over_user_agent` | 桌面 UA + `Sec-CH-UA-Mobile:?1` → lite |
| 73 | `test_save_data_downgrades_desktop_to_lite` | 桌面 + `Save-Data:on` → lite |
| 81 | `test_unknown_user_agent_defaults_to_desktop` | `curl/8.7.1` → full |
| 89 | `test_response_varies_on_user_agent_and_client_hints` | Vary 含 `User-Agent`、`Sec-CH-UA`、`Save-Data` |

### 图片 5 例（`verifier/test_media.py`）

| 行 | 测试名 | 关键断言 |
|---|---|---|
| 19 | `test_three_width_variants_are_real_images` | 320/640/1080 × WebP/JPEG 实际解码尺寸 |
| 29 | `test_photo_metadata_has_srcset_and_sizes` | 桌面与手机的 `srcset`、`sizes` 与宽度 |
| 58 | `test_media_content_type_cache_control_and_etag` | 类型、一年 immutable、ETag 与 304 |
| 69 | `test_all_variants_are_at_most_120kb` | 30 个变体逐个 ≤120KB |
| 84 | `test_missing_width_falls_back_to_640` | 删除 1080 后返回 640 文件与回退头 |

实测算术：

| 资产 | 320 JPEG 字节 | 320 WebP 字节 | 1080 JPEG 字节 | 1080 WebP 字节 |
|---|---:|---:|---:|---:|
| fire | 2,846 | 1,230 | 15,053 | 4,830 |
| cold | 3,102 | 1,124 | 16,223 | 4,788 |
| shelf | 5,528 | 2,654 | 27,830 | 9,046 |
| checkout | 2,846 | 1,066 | 14,213 | 4,368 |
| warehouse | 4,731 | 1,960 | 22,453 | 6,790 |

最大变体 27,830 字节（27.18KiB），小于 122,880 字节上限。源图 211,115–253,664 字节，用于证明基线的直接源图下载超限。

### 布局 6 例 + 交互 2 例（`verifier/web/`）

| 文件:行 | 测试名 |
|---|---|
| `layout.test.tsx:162` | 真实 Edge 375px：底部 tab 可见、顶栏/侧栏隐藏；DOM 底部 tab 有 3 个 `.nav-item` |
| `layout.test.tsx:172` | 真实 Edge 768px：侧栏可见、顶栏/底部 tab 隐藏；DOM 侧栏有 3 个 `.nav-item` |
| `layout.test.tsx:182` | 真实 Edge 1440px：顶栏可见、侧栏/底部 tab 隐藏；DOM 顶栏有 3 个 `.nav-item` |
| `layout.test.tsx:192` | 真实 Edge `grid_columns` 1/2/4、`card_field_count` 6/9/12（按公开 `[data-field]`），手机首图 `currentSrc` 路径以 `/320.webp` 结尾 |
| `layout.test.tsx:208` | 真实 Edge 三档 `scrollWidth`、`bodyScrollWidth` 均 ≤视口 |
| `layout.test.tsx:223` | 真实 Edge 三档及登录/抽屉状态可视交互控件 bounding box 宽高均 ≥44px |
| `interaction.test.tsx:81` | 点击卡片打开 `role=dialog` 抽屉，Escape 关闭 |
| `interaction.test.tsx:95` | `.reduced-motion` 根节点标记与 CSS 规则 |

### 回归 5 例（`verifier/test_regression.py`）

| 行 | 测试名 | 关键断言 |
|---|---|---|
| 21 | `test_regression_login_preserves_manager_session` | 错误口令 401、正确登录、`/api/auth/me` |
| 37 | `test_regression_filter_by_store_returns_only_that_store` | ST-007 共 34 条，全部同店 |
| 49 | `test_regression_pagination_has_no_overlap_and_stable_totals` | 600/30 页，两页 20 条不相交、顺序稳定 |
| 63 | `test_regression_statistics_match_seed_balances` | 600/18、区域 200×3、类别 120×5、状态 200×3 |
| 78 | `test_regression_submit_inspection_persists_and_cleans_up` | 登录后提交 201，id=601，持久化并清理 |

## 6. 三类规避与两个前端反例

命令同上，分别应用 `solution/evasions/*.patch` 到基线：

| 规避补丁 | 做法 | 后端结果 | 前端结果 | 合计 | 拦截证据 |
|---|---|---|---|---|---|
| `css-only.patch` | 服务端仍下发 12 字段，仅试图由前端隐藏 | 4 failed / 13 passed | 1 failed / 7 passed | 20/25 | 设备 6/9/12 字段数断言失败（`test_device.py:36,45,62,73`）；前端 mobile 卡片 `[data-field]` 12 个而非 6 个 |
| `ua-only.patch` | 只看 UA，忽略 Client Hints | 1 failed / 16 passed | 8 passed | 24/25 | Client Hint 优先失败（`test_device.py:62`） |
| `fixed-image.patch` | 所有宽度固定返回 1080 文件 | 2 failed / 15 passed | 8 passed | 23/25 | 三宽解码与缺失回退失败（`test_media.py:19,84`） |
| `fixed-fields.patch` | 前端固定渲染 12 字段，忽略 API 档位 | 17 passed | 1 failed / 7 passed | 24/25 | 手机/平板 `card_field_count` 应为 6/9，实际 12/12 |
| `frontend-fixed-image.patch` | 前端固定加载 1080 图，忽略 Photo 元数据 | 17 passed | 1 failed / 7 passed | 24/25 | 手机首图 `currentSrc` 以 `/1080.webp` 结尾，应 `/320.webp` |

原始输出（当前 verifier）：`evidence/compliance/evade-1.txt`、`evade-2.txt`、`evade-3.txt`、`fixed-fields-current.txt`、`frontend-fixed-image-current.txt`；两个反例在旧 verifier 下各前端 8/8（`fixed-fields-old.txt`、`frontend-fixed-image-old.txt`），当前 verifier 下各 1 failed / 7 passed。早期分文件快照在 `evidence/runs/evade-*-backend.txt` 与 `evade-*-web.txt`。五份补丁与参考补丁都经 `git apply --check` 验证可在基线上应用。

## 7. 真实浏览器与截图

命令（对参考解构建产物执行）：

```text
DATABASE_URL=... storecheck/.venv/Scripts/python.exe scripts/capture_evidence.py --output evidence/screenshots
```

结果：`{"screenshots": 9, "distinct": 9}`；每张图有实际 PNG 尺寸、SHA-256、caption 与通过的状态断言，`evidence/screenshots/manifest.json`；读数在 `evidence/ui-metrics.json`。

| 视口 | 顶栏 | 侧栏 | 底栏 | 列数 | 卡片字段 | 首图 currentSrc | scrollWidth | 最小触控 |
|---|---|---|---|---|---|---:|---|---|
| 1440×900 | flex | none | none | 4 | 12 | `/api/media/warehouse/640.webp` | 1440 | 62×44 |
| 768×1024 | none | flex | none | 2 | 9 | `/api/media/warehouse/640.webp` | 768 | 56.6×44 |
| 375×812 | none | none | flex | 1 | 6 | `/api/media/warehouse/320.webp` | 375 | 80×44 |
| 1440×900 + Save-Data | flex | none | none | 4 | 6 | `/api/media/warehouse/320.webp` | 1440 | 62×44 |

交互：手机点击卡片后抽屉打开；Escape 后 `[data-testid="inspection-drawer"]` detached；登录面板 8 个可点控件最小 64×44；抽屉最终截图中状态显示“已完成”，没有 `done`。9 张图已逐张目视检查，无空白、无英文枚举、无固定元素被截断。

替代解同样执行真实 Edge 脚本（输出 `alt-screenshots`）并断言通过；其证据存放在 `alt-ref` 分支的 `evidence/alt-screenshots/`。

## 8. 清单、种子与哈希

- `node scripts/seed.mjs` 输出：`seed=20261224`、`regions=3 stores=18 categories=5 inspections=600`、`status={"pending":200,"in_progress":200,"done":200}`、类别每个 120；完整输出 `evidence/runs/seed.txt`。
- `storecheck/app/seed_data.json` 的 SHA-256：`e7e9008195405eca176622294c384483e7979aa9848caf168608fcdab008d927`。
- `migrations/001_storecheck.sql` 的 SHA-256：`48225977a238c79c2c7e591fbeb458a564b1c967feacebe51c7a61cc9aa4d9a3`。
- 5 张源图 SHA-256 与字节数见 `evidence/media-source-sha256.txt`。
- 源文件计数命令在 `evidence/source-count.txt` 与 `evidence/source-count-reference.txt`；基线 21，参考/替代 27。
- `sha256sum -c MANIFEST.sha256` 与 `sha256sum -c verifier/MANIFEST.sha256` 的实跑结果：见 `evidence/runs/manifest-check.txt`（最新修复后为 599 项与 8 项，均 0 失败）。

## 9. 尚未完成的独立项

订单 AC3 要求“verifier 由工程师独立设计复核”。AI 已完成可自动验证的设计、正反例、规避拦截与真实浏览器证据；**独立人类工程师的复核签核未由 AI 冒充完成**，交接见任务目录 `human-review.json` 与 `human-review.md`。因此当前状态为“代码与证据冻结，待独立审查与人工签核”，未向平台提交 solution。

## 10. 公开仓库全新克隆复验（第 1 轮 commit `7220eac`）

公开仓库：`https://github.com/vivo21/p19140-storecheck-crossdevice`，默认分支 `review-p19140`，无 `main`。

命令（匿名，无 token）：

```text
git -c credential.helper= clone --depth 1 --branch review-p19140 https://github.com/vivo21/p19140-storecheck-crossdevice.git
cd storecheck
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
npm --prefix web ci
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck_verify bash verifier/run.sh
```

实测：

- 基线全新克隆：后端 `10 failed, 7 passed`，前端 `6 failed | 2 passed`，合计 16 failed / 9 passed；`evidence/runs/fresh-clone-baseline.txt`。
- 同一克隆 `git apply solution/adapt.patch` 并构建后：后端 `17 passed`，前端 `8 passed`，exit 0；`evidence/runs/fresh-clone-adapt.txt`。
- 同一克隆恢复基线、`git apply solution/alt.patch` 并构建后：后端 `17 passed`，前端 `8 passed`，exit 0；`evidence/runs/fresh-clone-alt.txt`。
- `solver-p19140` 干净克隆（第 2 轮已补入 `offline/`）：1 个 commit、483 个跟踪文件（含 404 个离线依赖文件）、0 个 `solution/verifier/evidence` 或凭据路径、应用源文件 21 个；`evidence/runs/fresh-clone-solver-tree.txt`。

匿名访问：`git -c credential.helper= ls-remote`、`codeload.github.com/.../tar.gz/refs/heads/review-p19140`、`github.com/.../blob/review-p19140/TASK.md`、`raw.githubusercontent.com/.../review-p19140/TASK.md` 均成功（HTTP 200 或 ls-remote exit 0）。

以上是第 1 轮受审快照的在线安装复验；第 2 轮改为自包含离线安装并重新复跑，见 §11。

## 11. 第 1 轮缺陷修复：`全程离线`

审查缺陷：仓库无离线 Python/npm 依赖，空缓存安装失败。已新增 `offline/` 并纳入 `review-p19140`：

- `offline/wheels/`：32 个 Python 3.13.14 / Windows x86_64 wheel（50.8MB），覆盖 `requirements-dev.txt` 的全部传递依赖。
- `offline/npm-cache/_cacache/`：370 个缓存文件（19.7MB），由 `storecheck/web/package-lock.json` 精确生成。
- `offline/bootstrap.sh`：`pip install --no-index --find-links offline/wheels` + `npm ci --offline --cache .offline/npm-cache` + `npm run build`；`verifier/run.sh` 在依赖缺失时自动调用它。
- `offline/README.md`：一条命令安装与等价手动离线命令。

离线复验在本地干净克隆 `fresh2/offline-clone` 上进行，设置 `HTTP_PROXY`/`HTTPS_PROXY` 指向不可用地址，仅使用仓库内 wheel 与 npm 缓存；不以下载浏览器二进制。

命令：

```text
export PATH=<node22>:$PATH
export PYTHON=<python3.13.14>
export HTTP_PROXY=http://127.0.0.1:9
export HTTPS_PROXY=http://127.0.0.1:9
export NO_PROXY=127.0.0.1,localhost
bash offline/bootstrap.sh
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck_review2 bash verifier/run.sh
```

实际结果（原始输出 `evidence/offline/install.txt`）：安装/构建以 `StoreCheck offline dependencies installed and frontend built.` 结束，exit 0。随后：

| 被测树 | 后端 | 前端 | 结果 | 原始日志 |
|---|---:|---:|---|---|
| 基线 | 10 failed / 7 passed | 6 failed / 2 passed | 16F/9P，exit 1 | `evidence/offline/baseline.txt` |
| `solution/adapt.patch` | 17 passed | 8 passed | 25/25，exit 0 | `evidence/offline/adapt.txt` |
| `solution/alt.patch` | 17 passed | 8 passed | 25/25，exit 0 | `evidence/offline/alt.txt` |
| `css-only.patch` | 4 failed / 13 passed | 8 passed | 21/25，exit 1 | `evidence/offline/evade-1.txt` |
| `ua-only.patch` | 1 failed / 16 passed | 8 passed | 24/25，exit 1 | `evidence/offline/evade-2.txt` |
| `fixed-image.patch` | 2 failed / 15 passed | 8 passed | 23/25，exit 1 | `evidence/offline/evade-3.txt` |

空缓存反例与正向结果独立复核：`pip install --no-index -r requirements-dev.txt` 在空缓存失败（第 1 轮原始输出）；现在 `offline/bootstrap.sh` 指定 `--no-index --find-links offline/wheels`；`npm ci --offline` 指定仓库内缓存。外部包源不可达时仍完成全部安装与测试。

## 12. 第 1 轮缺陷修复：触控目标误杀与私有选择器（第 2 轮快照，静态解析已被 §13 的真实 Edge 取代）

审查缺陷：`TASK.md` 只要求控件至少 44px，旧 verifier 硬编码 `--touch-target: 44px`；同时依赖未公开的 `.app-shell`、`.inspection-grid`、`inspection-card-600`、`inspection-drawer` 等私有钩子，导致 48px 合规实现与内部重命名实现被误杀。

修复：

- `TASK.md` 明确“44px 及以上均可、不限定 CSS 变量名/类名”，并公开抽屉 `role="dialog"`/名称、关闭按钮名称、登录入口文案与登录层行为。
- `verifier/web/layout.test.tsx`：用 `data-nav`/`.nav-item`/角色/可访问名称定位，从卡片祖先解析栅格，读取 CSS 自定义属性并递归解析 `var()`，只要求实际声明解析后的最小高度或宽度 `>=44px`；不再匹配字面 44px。
- `verifier/web/interaction.test.tsx`：用 `role="dialog"` + 名称、按钮文本与 `.reduced-motion`/CSS 规则断言，不再使用私有 `data-testid`。
- 新增 `solution/compliance/touch48-renamed.patch` 与 `touch48-renamed` 分支：`--touch-target` 改为 `48px`，同时改名 `.suite-shell`、`.record-board`、`.record-card`、`.close-action`、`.desktop-bar`、`.rail-nav`、`.tab-bar`，并改名 `data-testid`。

修复前/后实际复现（同一 48px-only 实现，`touch48-only` worktree）：

- 旧 verifier（commit `7220eac` 的测试）：`Test Files 1 failed | 1 passed (2)`、`Tests 1 failed | 7 passed (8)`，失败名称“触控目标：按钮、导航、输入与关闭控件至少 44px”，exit 1；`evidence/offline/touch48-old-verifier.txt`。
- 新 verifier（当前测试）：`Test Files 2 passed (2)`、`Tests 8 passed (8)`，exit 0；`evidence/offline/touch48-new-verifier.txt`。

合规变体完整 25 例：后端 `17 passed`、前端 `8 passed`（`evidence/offline/touch48-verifier.txt`，`touch48-renamed`）。真实 Edge（375×812、768×1024、1440×900）读数：6/9/12 字段、1/2/4 列、`scrollWidth` 等于视口、可视控件最小高度 48px、手机首图 320.webp、登录层最小边 48px、抽屉 Escape 关闭，`all_ok=true`；`evidence/offline/touch48-browser.json`。

基线仍为 16F/9P，参考解与替代解仍各 25/25，三类规避仍分别 21/25、24/25、23/25（`evidence/offline/` 全套日志）；没有因放宽断言而放过不完整实现。

§11–§12 的 `evidence/offline/` 是第 2 轮提交 `dcbf46b` 当时 verifier 的快照；此后把触控/溢出改为真实 Edge、导航/栅格改为完整 cascade（§13），再改为真实 Edge 计算值（§14），并都重新复跑全部矩阵。

## 13. 第 2 轮缺陷修复：静态 CSS 断言改为真实渲染/按视口 cascade（历史快照，导航/栅格已被 §14 取代）

第 2 轮审查提交为 `dcbf46b`，指出两项 high 误杀：触控断言只解析基础规则的 `px`，误杀 `3rem`/padding/inline/`min-height` 重置；桌面导航要求基础 `.topbar` 必须 `display:flex`，误杀 mobile-first。

修复：

- `verifier/browser_probe.py`：用真实 Microsoft Edge 在 1440×900、768×1024、375×812 三档打开当前 workspace 的构建产物，统计每个可视交互控件的 bounding box 宽高、`under44`、`scrollWidth`/`bodyScrollWidth`。`verifier/run.sh` 在每次前端测试前重新构建当前源码，并导出 `STORECHECK_PYTHON` 供 Vitest 调用。
- `verifier/web/layout.test.tsx` 的“无横向溢出”和“触控目标”两例改为消费真实 Edge 读数；不再只读 base CSS 的 `min-height`/`height` 或限定 px 单位。仍保留 8 个 Vitest 前端用例、25 例总数。
- 导航三态与 1/2/4 列改为 `valueAtWidth()`：在 375/768/1440 分别合并基础规则和匹配的 `@media`/`@container` 规则后判断；当前断点应有的导航区域只要求 `display` 非 `none`（不限定 `flex`/`grid`/`block`），其余要求隐藏；不再要求基础 `.topbar` 必须显示，也不把参考实现的默认显示写法当契约。
- 合规补丁：`solution/compliance/` 新增 `touch-3rem.patch`、`touch-padding-only.patch`、`touch-inline-style.patch`、`touch-min-height-zero.patch`、`mobile-first.patch`；保留已有 `touch48-renamed.patch`。

修复前/后实际结果（旧 verifier 指 `dcbf46b` 的 `layout.test.tsx`；新 verifier 为当前分支）：

| 合规变体 | 旧 verifier（仅前端） | 新 verifier 25 例 | 真实 Edge 最小触控 / under44 |
|---|---|---|---|
| `--touch-target:3rem` | `1 failed | 7 passed (8)` | 17+8 passed，exit 0 | 桌面 62×44（品牌链），手机 80×48；under44=0；按钮计算高度 48 |
| padding-only | `1 failed | 7 passed (8)` | 17+8 passed，exit 0 | 桌面 56×44，手机 72×48；under44=0 |
| inline-style 48px（CSS 变量 20px） | `1 failed | 7 passed (8)` | 17+8 passed，exit 0 | 桌面 62×44，手机 80×48；under44=0 |
| `.inspection-card{min-height:0}` | `1 failed | 7 passed (8)` | 17+8 passed，exit 0 | 桌面 62×44，手机 80×44；under44=0 |
| mobile-first `.topbar` 默认隐藏、1200px 显示 | `1 failed | 7 passed (8)` | 17+8 passed，exit 0 | 桌面 62×44，手机 80×44；under44=0 |
| 48px + 重命名内部 DOM 钩子 | 旧静态断言通过 | 17+8 passed，exit 0 | 桌面 62×44，手机 80×48；under44=0 |

日志在 `evidence/compliance/`：每个变体有 `*-old.txt`、`*-current.txt`、`*-browser.json`；`baseline.txt`、`reference.txt`、`alt.txt`、`evade-1/2/3.txt` 为当前新 verifier 结果。新 verifier 下基线仍 16F/9P，参考/替代各 25/25，规避仍 21/25、24/25、23/25；因此放宽写法未放过真实不足 44px 的实现。

8 个前端用例的分布（第 2 轮快照）：手机/平板/桌面导航、栅格为 jsdom + 按视口 cascade；无横向溢出、触控目标为真实 Edge；抽屉 Escape、减少动效为 jsdom。仍为 5 个测试模块、25 个用例。第 3 轮已把导航/栅格改为真实 Edge 的 `nav` 可见性与 `grid_columns`，见 §14。

触控探针在 375px 还实际打开「店长登录」与巡检详情抽屉，再测其中控件；参考解、替代解和全部 6 个合规变体的 `profiles.*.under44`、`states.login.under44`、`states.drawer.under44` 均为空（见 `evidence/compliance/*-browser.json`）。基线在该探针下仍因 375/768 横向溢出与小于 44px 的控件失败，说明真实浏览器断言没有放过不完整实现。

## 14. 第 3 轮缺陷修复：导航/栅格改为真实 Edge 计算值（当前 verifier）

第 3 轮审查提交为 `1eb3d9d`，指出导航/栅格 verifier 仍只识别旧式 `min-width:`/`max-width:` 媒体查询；仅将三条媒体查询改为等价的现代 range 语法（`width <= 767px`、`width >= 768px` 且 `width <= 1199px`、`width >= 1200px`）后，真实 Edge 三档行为全对，但旧 verifier 出现 3 个前端失败（375 底部 tab、768 侧栏、375 栅格）。

修复：

- `verifier/browser_probe.py` 的 `MEASURE_JS` 对 `[data-nav="..."]` 记录 `exists`/`display`/`visible`（`element.checkVisibility` 与 bounding box），并从巡检卡片沿祖先查找承载卡片的 grid，输出真实 `grid_columns`；可视控件同样用 `checkVisibility` 与 bounding box 过滤。移动端登录/抽屉改用 `.nav-item` 的可访问文案（账户、巡检）、`main button` 文案（店长登录）与卡片图片定位，不再依赖导航按钮顺序或 `main button.first`。
- `verifier/web/layout.test.tsx` 的导航三态与栅格两例改为消费真实 Edge 的 `profiles[*].nav` / `profiles[*].grid_columns`，不再解析 CSS 文本；旧的 `valueAtWidth()`/`atRuleApplies()`/`columnCount()` 静态解析已从断言中移除。前端仍为 8 例、总数 25。
- 合规补丁：`solution/compliance/range-syntax.patch`（三条媒体查询改为 `width <= 767px`、`width >= 768px` and `width <= 1199px`、`width >= 1200px`）与 `solution/compliance/rem-media.patch`（`47.9375rem`、`48rem`、`74.9375rem`、`75rem` 等价写法）。两者 `git apply --check` 通过。

修复前后实际结果：

| 合规变体 | 旧 verifier（`1eb3d9d` 的 `layout.test.tsx`，仅前端） | 当前 verifier 25 例 | 真实 Edge 三档导航 / 栅格 / under44 |
|---|---|---|---|
| `range-syntax.patch` | `3 failed | 5 passed (8)` | 17+8 passed，exit 0 | 1440 顶栏、4 列；768 侧栏、2 列；375 底栏、1 列；under44=0 |
| `rem-media.patch` | `3 failed | 5 passed (8)` | 17+8 passed，exit 0 | 1440 顶栏、4 列；768 侧栏、2 列；375 底栏、1 列；under44=0 |

日志在 `evidence/compliance/`：`range-syntax-old.txt`、`range-syntax-current.txt`、`range-syntax-browser.json`、`rem-media-old.txt`、`rem-media-current.txt`、`rem-media-browser.json`。同一轮重跑了基线、参考/替代、6 个旧合规变体与三类规避（日志为当时 verifier 输出）：基线仍 16F/9P，参考/替代与 8 个合规变体各 17+8 passed，三类规避当时为 21/25、24/25、23/25；最新字段断言后 css-only 变为 20/25，见 §15。所有当前浏览器 JSON 的 `profiles.*.nav` 与 `grid_columns` 均按真实渲染记录。

## 15. 最新审查缺陷修复：前端字段数与手机 currentSrc 断言（当前 verifier）

最新审查 `review.json`（`round=1`，受审 `94654acb80996c03e7de3994d152b296eab1e80c`）指出两项 high：verifier 未断言前端卡片的 6/9/12 字段数，且未断言手机 `currentSrc=320`；固定渲染 12 字段与固定加载 1080 图的实现仍 25/25 通过。

修复：

- `TASK.md` 公开稳定的字段计数契约：每张巡检卡片的每个字段块（含 `photo`）必须带 `data-field="<字段名>"` 属性，按 `[data-field]` 数量核对 6/9/12；手机首图 `currentSrc` URL path 以 `/320.webp` 结尾。参考解、替代解、3 类规避与 8 个合规变体均已在 `InspectionCard.tsx` 的字段块添加 `data-field={key}`。
- `verifier/browser_probe.py` 的 `card_field_count` 改为 `card.querySelectorAll('[data-field]').length`；首图优先定位 `main [data-field="photo"] img`，读取真实 `currentSrc`。
- `verifier/web/layout.test.tsx` 的布局用例（`layout.test.tsx:192`）并入 `profiles.mobile.card_field_count == 6`、`tablet == 9`、`desktop == 12`，以及手机 `first_image_src` 的 URL path 以 `/320.webp` 结尾。前端仍为 8 例、总数 25。
- 新增两个反例补丁：`solution/evasions/fixed-fields.patch`（前端固定渲染 12 字段）与 `solution/evasions/frontend-fixed-image.patch`（前端固定加载 1080 图、移除 `srcSet/sizes`）。

修复前后实际结果：

| 被测树 | 旧 verifier（`94654ac` 的 `layout.test.tsx`） | 当前 verifier | 命中断言 |
|---|---|---|---|
| `fixed-fields.patch` | 后端 17 passed + 前端 8 passed | 后端 17 passed + 前端 1 failed / 7 passed | 手机 `card_field_count` 12 ≠ 6 |
| `frontend-fixed-image.patch` | 后端 17 passed + 前端 8 passed | 后端 17 passed + 前端 1 failed / 7 passed | 手机 `currentSrc` 为 `/1080.webp`，应 `/320.webp` |
| 参考解 / 替代解 / 8 个合规变体 | 各 25/25 | 各 17+8 passed | 字段数 6/9/12、手机首图 320.webp、其余断言全过 |
| 基线 | 16F/9P | 16F/9P | 字段计数为 0、其余布局/触控失败 |
| `css-only.patch` | 21/25 | 20/25（后端 4F/13P + 前端 1F/7P） | 新增命中前端 mobile 字段数 12 ≠ 6 |
| `ua-only.patch` / `fixed-image.patch` | 24/25 / 23/25 | 24/25 / 23/25 | 原断言继续拦截 |

日志在 `evidence/compliance/`：`fixed-fields-old.txt`、`fixed-fields-current.txt`、`fixed-fields-browser.json`、`frontend-fixed-image-old.txt`、`frontend-fixed-image-current.txt`、`frontend-fixed-image-browser.json`；当前矩阵日志为 `baseline.txt`、`reference.txt`、`alt.txt`、`evade-1/2/3.txt` 与各合规变体 `*-current.txt`。所有正确实现当前浏览器 JSON 的 `card_field_count` 为 6/9/12，手机 `first_image_src` 以 `/320.webp` 结尾。

## 16. 最新审查缺陷修复：浏览器探针加载竞态与延迟回归（当前 verifier）

最新审查 `review.json` / `review.md`（`round=2`，受审 `62355705e6c040b05268f9dcda3104b2746a9f34`，delivery SHA `4f6e5577...`）指出 1 项 high：`browser_probe.py` 在 `page.goto(..., wait_until="networkidle")` 后只等待 `main button`，而分页按钮在数据到达前就已渲染，探针可能在卡片未渲染时测量，读到 `grid_columns=0`、`card_field_count=0`、`first_image_src=null`。审查方在合规 `touch-padding-only` 变体上 9 次运行出现 1 次 `desktop: expected +0 to be 4`，随后 8 次通过；临时将首屏 `getInspections` 延迟 1.5 秒可稳定复现三档 0/None。

根因与复现：

- `storecheck/web/src/App.tsx` 的 `<footer className="pager">` 在 `pageData` 到达前就位于 `main`，旧就绪条件 `main button` 立即满足；`storecheck/web/src/api.ts` 的 `getInspections` 若延迟发起，`networkidle` 可能在请求开始前就返回，随后 `MEASURE_JS` 从 `main [data-field="photo"] img`/`main img` 找不到卡片，返回 0/None。
- 修复前证据：在合规 `solution/compliance/touch-padding-only.patch` 上注入 1500ms `fetch` 延迟后运行旧探针，desktop/tablet/mobile 均为 `grid_columns=0`、`card_field_count=0`、`first_image_src=null`（`evidence/compliance/probe-race-before.json`）；同一轮的抽屉状态已是 6 字段、320 图。

修复：

- `verifier/browser_probe.py` 新增 `READY_JS` / `wait_for_inspection_ready`：每次导航后等待 `main [data-field="photo"] img` 存在、`main [data-field]` 数量 >0、图片 `currentSrc` 非空且 `complete`/`naturalWidth>0`，随后等待 `document.fonts.ready` 与两帧 `requestAnimationFrame`。无 `data-field` 的基线树使用 `main` 内可点击卡片中的已加载图片作为回退，不会因页脚按钮提前测量。
- 登录态等待 `role="dialog"` 可见、无运行中动画、至少两个输入与「稍后再说」「登录」按钮；抽屉等待 `role="dialog"` 可见、无障碍名称为「巡检详情」、「关闭详情」按钮与动画结束。页面默认超时 30 秒。
- 探针新增启动稳定性：uvicorn 健康检查 40 秒，失败（含进程提前退出）最多重试 3 次，使用新端口，失败时把服务器输出尾部写入错误；这消除了压力运行中出现的 `StoreCheck server did not become healthy` 瞬时失败。
- `verifier/run.sh` 在每次前端验收中默认导出 `STORECHECK_PROBE_DELAY_MS=1200`；探针通过 `page.add_init_script` 在页面内延迟 `/api/inspections` 请求，标准 `bash verifier/run.sh` 即可回归就绪等待。`STORECHECK_PROBE_DELAY_MS` 可覆盖或置 0，测试用例仍为 17+8=25。

修复后实际结果（同一 `touch-padding-only` 合规实现，1500ms 延迟）：

| 视图 | 修复前旧探针 | 修复后当前探针 |
|---|---|---|
| desktop | grid=0，fields=0，img=null | grid=4，fields=12，img=`.../640.webp` |
| tablet | grid=0，fields=0，img=null | grid=2，fields=9，img=`.../640.webp` |
| mobile | grid=0，fields=0，img=null | grid=1，fields=6，img=`.../320.webp` |
| login / drawer | 旧探针 base 已失准 | 两者 `interactive_count>0`、`under44=[]`、可达 |

修复后证据：`evidence/compliance/probe-race-after.json`。重复压力（`STORECHECK_PROBE_DELAY_MS=1500`，完整 `verifier/run.sh`）：参考、替代与 8 个合规实现各 3 次，`touch-padding-only` 额外累计 10 次，共 **37/37** 次后端 17 passed、前端 8 passed、exit 0；摘要见 `evidence/compliance/probe-race-stress.txt`，完整原始日志为任务目录 `round9-stress-*.txt`。最终代码下基线仍 16F/9P（`round9-baseline.txt`），`css-only` 20/25、`ua-only` 24/25、`fixed-image` 23/25、`fixed-fields` 与 `frontend-fixed-image` 各 24/25（`round9-*.txt`，日志已刷新到 `evidence/compliance/` 的 `baseline.txt`、`evade-1/2/3.txt`、`*-current.txt` 与 `*-browser.json`）。

最终 commit 的本地 `git archive` 全新目录离线复验日志为任务目录 `round10-final-*.txt`；该复验在提交后执行，结果记入工作台 `selfcheck.md` 与交付正文。`evidence/compliance/probe-race-regression.txt` 汇总了修复前后探针 JSON、37 次压力与最终代码下基线/反例结果。
