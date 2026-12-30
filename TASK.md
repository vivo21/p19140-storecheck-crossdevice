# StoreCheck 门店巡检看板：跨端适配任务

## 1. 背景

StoreCheck 是一套虚构连锁门店的巡检看板。桌面端已经能查看 600 条合成巡检记录，但现有实现把桌面端 12 个字段整包下发给所有设备，窄屏会横向溢出，导航在 375px 下挤占内容，触控目标偏小，图片始终读取最大的源图。

任务是在保留既有登录、巡检提交、按门店筛选、分页与统计能力的前提下，把同一套看板改为在 **375px、768px、1440px** 三档宽度和键盘、触摸输入下都可用。

## 2. 初始工程

- `storecheck/app/`：FastAPI + SQLAlchemy 2 + Alembic + Pillow；SQLite 不在范围内，使用 PostgreSQL 17.6。
- `storecheck/web/`：React 18 + TypeScript + Vite，测试使用 Vitest + jsdom。
- `storecheck/app/seed_data.json`：由 `scripts/seed.mjs` 以 `SEED=20261224` 生成。数据固定为 3 个区域、18 家门店、5 类巡检项、600 条巡检记录；状态、类别与区域分布均衡，供分页与统计回归使用。
- `migrations/001_storecheck.sql`：表结构与索引；Alembic 的 `0001_storecheck` revision 执行此文件。
- `storecheck/app/static/media/`：5 个巡检场景的 Pillow 色块合成源图与 320/640/1080 三宽、WebP/JPEG 双格式变体。
- `offline/`：自包含离线依赖（Python wheelhouse、npm 离线缓存与 `bootstrap.sh`）；环境安装与前端构建不访问公网。

应用入口是 `app.main:app`，工厂为 `create_app(database_url=None, media_dir=None)`。请保持 `app.state.engine`、`app.state.session_factory` 与 `app.state.media_dir` 可访问。启动命令见 `storecheck/README.md`。

## 3. 必须达成的行为

### R1 设备检测与响应裁剪

`GET /api/inspections` 接受 `page`（默认 1）、`page_size`（默认 20，最大 50）、`store_id`、`category_id`、`status`。默认按 `scheduled_at` 倒序、`id` 倒序，返回 `items`、`pagination`、`device`、`filters`。

设备判定优先级如下，结果必须是 `lite`、`standard` 或 `full`：

1. `Save-Data: on` 强制 `lite`。
2. 否则若存在 `Sec-CH-UA-Mobile`：
   - `?1` 为 `lite`；
   - `?0` 且 `Sec-CH-UA-Platform` 为 `Android`、`iPadOS`、`iOS` 或 `Chrome OS` 时为 `standard`；
   - `?0` 且平台为 `Windows`、`macOS` 或 `Linux` 时为 `full`；
   - 平台未知时仅复判 UA 是否为平板，否则 `full`。
3. 否则按 User-Agent：iPad/Tablet 或“Android 但不含 Mobile”→ `standard`；iPhone/Windows Phone 或“Mobile 且非平板”→ `lite`；其余（含 `curl` 等未知 UA）→ `full`。

每个 `item` 的字段必须恰好是：

| 档位 | 数量 | 字段（按此顺序） |
|---|---|---|
| `lite` | 6 | `id, store_name, category, status, scheduled_at, photo` |
| `standard` | 9 | `id, store_name, region, category, status, priority, assignee, scheduled_at, photo` |
| `full` | 12 | `id, code, store_id, store_name, region, category, status, priority, assignee, scheduled_at, score, photo` |

`device` 为 `{"tier","field_count","field_names"}`，`field_count` 与 `field_names` 必须与实际字段一致。列表响应必须带：

```text
Vary: User-Agent, Sec-CH-UA, Sec-CH-UA-Mobile, Sec-CH-UA-Platform, Save-Data
```

`photo` 是对象：`asset`、`alt`、`width`、`url`、`jpeg`、`srcset`、`sizes`。`url` 和 `jpeg` 指向该档位宽度；`srcset` 只列出该档位允许的 WebP 宽度（lite 仅 320，standard 320+640，full 三档），`sizes` 为：

- lite：`100vw`
- standard：`(min-width: 768px) 50vw, 100vw`
- full：`(min-width: 1200px) 25vw, (min-width: 768px) 50vw, 100vw`

`GET /api/inspections/{id}` 的详情保留基础字段，并附 `title`、`notes`、`store_address`、`assignee`、`region`、`priority`；详情同样遵循 `Vary` 与 Photo 规则。路径不存在返回 404。

### R2 图片三宽双格式

`GET /api/media/{asset}/{width}.{fmt}`：

- `asset` 只允许 `fire`、`cold`、`shelf`、`checkout`、`warehouse`；
- `width` 只允许 `320`、`640`、`1080`；`fmt` 只允许 `webp`、`jpeg`；
- 响应宽高比为 4:3，实际像素宽等于请求宽度；`Content-Type` 与格式一致；
- 成功响应带 `Cache-Control: public, max-age=31536000, immutable`、强 `ETag`；相同 `If-None-Match` 返回 304；
- 每个变体文件必须不超过 120KB；
- 当请求宽度的对应文件缺失时，回退到同资产同格式的 640 文件，返回 200 且带 `X-Media-Fallback: 640`；
- 非法资产、宽度、格式或前导零宽度返回 404 JSON。

不要用外部网络图片或真实照片替代；媒体源为仓库内的 Pillow 色块图。

### R3 登录、筛选、分页、统计、提交回归

- `POST /api/auth/login` 接受 `username`、`password`，成功返回 `token` 与 `manager`，错误返回 401。演示账号 `duty_manager` / `storecheck-demo` 可用环境变量覆盖；它是本地演示值。
- `GET /api/auth/me` 需要 `Authorization: Bearer <token>`。
- `GET /api/inspections?store_id=ST-007&page=1&page_size=50` 只返回该门店记录，且 `total` 与页数正确。
- `page=1/2`、`page_size=20` 的 600 条记录不得重叠；总页数 30。
- `GET /api/stats` 返回 `total=600`、`store_count=18`、三个区域各 200、五个类别各 120、三个状态各 200。
- `POST /api/inspections` 需要 Bearer 登录，接受门店、类别、标题、优先级、负责人、计划时间与备注，返回 201 并持久化；不要产生重复或丢失。

### R4 三断点布局与交互

CSS 像素断点：

- **375px 手机**：底部 tab 导航、单列栅格；顶栏与侧栏隐藏。
- **768px 平板**：左侧栏导航、两列栅格；顶栏与底部 tab 隐藏。
- **1440px 桌面**：顶部栏导航、四列栅格；侧栏与底部 tab 隐藏。

导航在三个断点分别提供底部 tab、侧栏、顶栏三个 DOM 区域（`data-nav` 为 `bottom-tabs`、`sidebar`、`topbar`），每个区域有巡检、统计、账户三个入口（`.nav-item`）。

媒体查询可使用 `min-width`/`max-width`、现代 range 语法（如 `width >= 768px`）、`rem`/`em` 或 `@container` 等等价写法；验收只看真实渲染结果，不限定媒体查询语法。

所有档位不得出现横向溢出：`scrollWidth` 不得超过 `innerWidth`；根节点、应用容器、图片必须有宽度约束。

可点击控件（按钮、导航项、输入、选择器、链接、关闭控件）在可视状态下高度和宽度至少 44px。任何实际最小宽高达到 44px 及以上的实现均可（例如 44px、48px）；不限定 CSS 变量名、类名或声明写法。

账户入口保留「店长登录」按钮；点击后打开含账号、密码输入与「稍后再说」「登录」按钮的登录弹层，登录层的可视控件也满足 44px 下限。

每张巡检卡片的字段数量必须与当前 API 档位一致（6/9/12）：每个字段块（含 `photo`）必须带 `data-field="<字段名>"` 属性，字段名与 API 字段一致；验收按卡片内 `[data-field]` 的数量核对。手机端图片实际选中的 `currentSrc` 必须为 320 宽（URL path 以 `/320.webp` 结尾）；图片通过 `src` + `srcSet` + `sizes` 使用服务端 Photo 元数据。

抽屉：

- 点击巡检卡片打开详情抽屉；按 Escape 关闭；
- 抽屉使用 `role="dialog"`，无障碍名称为「巡检详情」；关闭按钮的无障碍名称为「关闭详情」。
- 抽屉内显示中文状态，不直接打印 `pending`/`in_progress`/`done`；
- `prefers-reduced-motion: reduce` 时根节点进入 `.reduced-motion`，CSS 取消动画与过渡。

所有用户可见文案为简体中文；状态、优先级、活动类型通过中文映射显示，不直接渲染接口枚举。

## 4. 验收

隐藏验收器包含 5 个测试模块、25 个用例：

1. 设备检测与接口裁剪 7 例；
2. 图片变体 5 例；
3. 布局 6 例（三个导航形态、栅格 1/2/4、卡片 6/9/12 个 `[data-field]` 字段、手机首图 `currentSrc` 为 320 宽、无横向溢出与至少 44px 触控均由真实 Edge 测量实际渲染；不限定媒体查询语法或 CSS 声明写法）；
4. 交互 2 例（jsdom 中抽屉 Escape、减少动效）；
5. 回归 5 例（登录、按门店筛选、分页、统计、提交）。

初始工程在验收器上的预期结果是 16 failed / 9 passed：设备 5 败 2 过，图片 5 败，布局交互 6 败 2 过，回归 5 过。

验收器还检查：只隐藏字段但接口仍下发 12 字段、只按 UA 判断且忽略 Client Hint、固定单一图片宽度这三类规避实现，必须分别在接口、检测、变体断言失败；另检查前端固定渲染 12 字段与前端固定加载 1080 图片两个反例，必须分别在卡片字段计数与手机 `currentSrc` 断言失败。

## 5. 限制

- 数据、门店名、人名、地址均为合成；不得引入真实客户、真实员工、真实门店照片或生产凭证。
- 不依赖外部 CDN、真实推送通道、域名证书与第三方在线素材；推送在 `app/services/push.py` 是空桩，登录态在 `app/deps.py` 注入测试店长。
- 不要修改数据库表结构来规避 API 契约；允许在保持回归功能的前提下重构查询与服务分层。
