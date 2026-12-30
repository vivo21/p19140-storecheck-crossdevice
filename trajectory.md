# StoreCheck 跨端改造三轮轨迹

本轨迹记录同一道题的三轮实现过程。每轮都保留“观察 → 决策 → 动作 → 验证 → 残留风险”的结构；所有命令在仓库根目录或文中标明的目录执行，原始输出在 `evidence/runs/`。

## 第 1 轮：设备检测与服务端字段裁剪

### 观察

初始接口对 iPhone、iPad、桌面 Chrome 与 `curl` 都返回 12 个字段，`Vary` 只有 `User-Agent`。`app/deps.py` 的检测只看 UA 是否包含 `Mobile`，没有三档模型，也没有 Client Hints 与 Save-Data。执行 `DATABASE_URL=... python -m pytest verifier/test_device.py -q`，7 例中 5 失败、2 通过：桌面与未知 UA 碰巧返回 12 字段，手机/平板/Client Hint/Save-Data/Vary 失败。

### 决策

把“设备识别”和“字段裁剪”拆开：

1. 识别结果独立为 `DeviceProfile(tier, fields, image_width)`。
2. `Sec-CH-UA-Mobile` 与 `Sec-CH-UA-Platform` 优先于 UA；`Save-Data: on` 强制 `lite`；未知 UA 回桌面。
3. 字段集固定为 6/9/12，字段顺序也固定，避免序列化漂移。
4. 列表和详情都写 `Vary: User-Agent, Sec-CH-UA, Sec-CH-UA-Mobile, Sec-CH-UA-Platform, Save-Data`。

参考解把识别放进 `app/device.py` 的 `DeviceProfileMiddleware`，把 `request.state.device` 交给序列化器。替代解不用中间件，而在 `app/deps.py` 增加 `get_device_profile` 依赖，由 FastAPI `Depends` 注入。

### 动作

- 新增 `storecheck/app/device.py`：三档字段、图片档位、UA 平板/手机判定、Client Hints 优先级。
- 修改 `storecheck/app/serializers.py`：按 `profile.fields` 输出；`device` 元数据同步字段数量与字段名。
- 修改 `storecheck/app/main.py`：列表/详情路由读取 profile，写 `Vary`。
- 修改 `storecheck/web/src` 的卡片与类型，按服务端 `field_names` 渲染，不再假定桌面 12 字段。
- 演练替代解时，把设备依赖从中间件改为 `Depends(get_device_profile)`，行为保持一致。

### 验证

```text
17 passed  # 三档字段 6/9/12、Client Hint 优先、Save-Data、未知 UA、Vary 均过
```

命令与完整输出：`evidence/runs/reference-full.txt`（17 passed + 8 passed）；基线：`evidence/runs/baseline-backend.txt`（设备 5 failed / 2 passed）。

### 残留风险

不同浏览器是否主动发送 `Sec-CH-UA-Mobile` 受浏览器版本影响；因此参考解保留 UA 兜底，并在真实 Edge 脚本中显式注入 Client Hints 验证“客户端提示优先”的一侧。没有加服务端缓存，避免把设备档位错缓存给另一台设备。

## 第 2 轮：图片三宽双格式与缺失回退

### 观察

基线 `/api/media/fire/320.webp` 返回 1440×1080 的 JPEG 源图；`Content-Type` 为 `image/jpeg`，没有 `Cache-Control` 与 `ETag`，`photo` 是字符串。图片组 5 例全败；源图 211–254KB，超过 120KB。

### 决策

1. 生成阶段把 1440×1080 的 5 张 Pillow 色块源图派生成 320×240、640×480、1080×810 的 WebP/JPEG 共 30 个变体，变体写入仓库，运行时只读。
2. `photo` 变为对象，按档位只给出允许宽度；`srcset` 与 `sizes` 与档位绑定。
3. 端点对同资产同格式的缺失宽度回退到 640，并显式写 `X-Media-Fallback: 640`，不能静默 404。
4. 强 `ETag` 用响应体字节的 SHA-256，`Cache-Control` 为一年不可变；支持 `If-None-Match` 304。

### 动作

- 修改 `storecheck/scripts/generate_media.py`，生成并提交 30 个变体。
- 修改 `storecheck/app/services/media.py`：读 `variants/{asset}/{width}.{fmt}`；缺失时读 640；计算 ETag/Cache。
- 修改 `storecheck/app/serializers.py` 的 `photo` 元数据与 `srcset/sizes`。
- 修改 `storecheck/app/main.py`：媒体响应的条件请求与 304。
- 前端 `<img>` 使用 `src`、`srcSet`、`sizes` 和 `alt`；手机档位只给 320，实际浏览器 `currentSrc` 断言为 320。

### 验证

```text
5 passed  # 三宽真实解码、srcset/sizes、类型与缓存、所有变体 ≤120KB、缺失回退 640
```

实测变体：30 个全部小于 120KB；最大 1080 JPEG 为 `shelf/1080.jpeg`，27,830 字节；320 变体最大为 `shelf/320.jpeg`，5,528 字节；`320.webp` 最大 2,654 字节。原始 CSV 与此处逐项核对见 `EVIDENCE.md` 的实测表。

### 残留风险

浏览器在 `srcset` 同时给出多档时会按设备像素比和布局宽度自行选择，所以手机档位只列 320 才能保证移动端不下载更大图；桌面可能选择 640 或 1080，这属于浏览器正常协商。媒体文件在进程内没有缓存，但文件读取与 ETag 计算均为本地操作，基准证据未把它当作性能卖点。

## 第 3 轮：三断点布局、触控与无障碍

### 观察

基线只有顶栏，固定 4 列，`min-width: 1120px`，按钮最小高度 34px，没有侧栏/底部 tab，也没有 reduced-motion 处理。布局与交互 8 例中 6 失败、2 通过（桌面顶栏与抽屉 Esc 恰好可用）。真实 375px 视口存在横向滚动，顶栏文字被压缩。

### 决策

- 使用一套 DOM 和三种导航：`topbar`、`sidebar`、`bottom-tabs`，用 CSS 断点切换显示；不复制页面逻辑。
- 手机底部固定 tab，主内容留出底部空间；平板使用 88px 侧栏；桌面保留顶栏。
- 栅格列为 1/2/4；根节点与图片设置 `max-width: 100%`、`overflow-x: clip`。
- 所有交互控件最小高度/宽度用 `--touch-target: 44px` 统一约束。
- 抽屉 Escape 关闭；`prefers-reduced-motion` 时根节点加 `.reduced-motion` 并在 CSS 取消动画与过渡。
- 所有状态、优先级、抽屉状态用中文映射，避免 `done`/`high` 直接出现在屏幕上。

### 动作

- 新增 `Navbar.tsx`、`InspectionGrid.tsx`、`InspectionCard.tsx`、`LoginPanel.tsx`、`hooks/useReducedMotion.ts`。
- 重写 `App.tsx` 以组合这些组件，保留登录、筛选、分页、统计与抽屉。
- 在 `styles.css` 增加 `--touch-target`、三个断点、`overflow-x: clip`、移动端底部安全区 padding、reduced-motion 规则。
- 参考解用 `@media`；替代解在 `.layout-root` 上设 `container-type: inline-size`，把三个断点改为 `@container`，同时设备识别改为依赖注入。

### 验证

真实 Edge（Playwright 1.51.0，headless）三档读数：

| 视口 | 导航显示 | 栅格列 | 卡片字段 | 浏览器选中的图片 | 横向溢出 |
|---|---|---|---|---|---|
| 1440×900 | 顶栏 flex | 4 | 12 | 桌面选择 640 | 无（scrollWidth=1440） |
| 768×1024 | 侧栏 flex | 2 | 9 | 640 | 无（scrollWidth=768） |
| 375×812 | 底部 tab flex | 1 | 6 | 320.webp | 无（scrollWidth=375） |

9 张截图位于 `evidence/screenshots/`，每张有实际尺寸、sha256、caption 与 DOM 断言，互不相同；人工检视确认抽屉最终画面不透明、状态为“已完成”、没有英文枚举。完整读数在 `evidence/ui-metrics.json` 与 `evidence/screenshots/manifest.json`。

```text
8 passed  # 布局 6 + 交互 2
```

### 残留风险

jsdom 不做真实排版，所以导航三态、栅格 1/2/4、卡片 `[data-field]` 字段数 6/9/12、手机首图 `currentSrc` 320 宽、触控目标与横向溢出直接由同一 Vitest 工程调用真实 Edge 测量实渲染边界（导航看 `checkVisibility` 与 bounding box，栅格取承载卡片的 grid 计算列数）；抽屉与减少动效在 jsdom 中检查。媒体查询语法不限，range 语法、rem/em 与 `@container` 等等价写法均由浏览器实际计算。浏览器地址栏、系统字体差异可能让换行略有不同，因此主布局证据不依赖逐像素的固定截图；以滚动宽度、列数与控件边界为准。

## 收束

- 参考解：`solution/adapt.patch`，应用后 27 个应用源文件，25/25 通过。
- 替代解：`solution/alt.patch`，DI + 容器查询，25/25 通过；10 组请求 × 3 档响应 30/30 逐字段相等。
- 规避：CSS-only 字段隐藏 20/25（后端 4 败 + 前端字段数 1 败）；只认 UA 24/25；固定 1080 图片 23/25。
- 基线：16 failed / 9 passed，符合 5/5/6 的失败分布与 5 条回归全过。
- 验证器泛化回归：48px 且重命名内部类名/testid 的合规变体 25/25；旧 verifier 对同一 48px 实现误报 1 项（`touch48-old-verifier.txt`），改为解析 CSS 变量数值与可访问契约后通过。
- 离线复验：仅用 `offline/wheels` 与 `offline/npm-cache` 完成安装、构建并复跑全部矩阵；证据在 `evidence/offline/`。
- 触控/布局泛化：3rem、padding-only、inline-style、min-height:0、mobile-first 五个合规变体均 25/25；旧静态断言分别误报 3rem 与 mobile-first，新版本改测真实 Edge 并完整合并视口 cascade。
- 媒体查询语法泛化：range 语法与 rem 媒体查询两个合规变体均 25/25；旧静态解析器只识别 px 型 `min-width:`/`max-width:`，对两者各误报 3 个前端用例；新版本改用真实 Edge 的导航可见性与栅格列数，不再解析媒体查询文本。
- 字段/图片断言回归：前端固定渲染 12 字段与前端固定加载 1080 图两个反例，在旧 verifier 下各前端 8/8 通过，当前 verifier 下各 1 failed/7 passed（分别命中卡片字段数与手机 currentSrc 断言）；参考、替代与 8 个合规变体仍 25/25。
- 探针加载就绪回归：旧探针只等 `main button`，会命中数据到达前就已存在的页脚分页按钮；在 1.5 秒延迟 `fetch` 的同一合规实现上，旧探针三档读到 grid=0、字段=0、首图为空。当前探针等待 `main [data-field="photo"] img`、字段标记、图片 complete/currentSrc、弹层内容与动画结束，并支持 1.2 秒默认延迟请求回归与服务器启动重试；10 个正确实现各 3 次、touch-padding 10 次完整运行均 25/25。
