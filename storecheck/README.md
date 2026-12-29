# StoreCheck 门店巡检看板（初始工程）

虚构门店巡检看板：3 个区域、18 家门店、5 类巡检项、600 条固定合成记录。桌面端可运行，但窄屏布局、设备字段裁剪、图片变体和无障碍动效仍待完成。

## 环境

| 组件 | 测试版本 |
|---|---|
| Python | 3.13.14 |
| Node.js | 22.23.4 |
| PostgreSQL | 17.6，端口 5433 |
| FastAPI / SQLAlchemy / Alembic | 0.115.14 / 2.0.41 / 1.16.5 |
| React / Vite / Vitest | 18.3.1 / 5.4.14 / 2.1.9 |

所有依赖版本锁定在 `requirements.txt`、`requirements-dev.txt` 与 `web/package-lock.json`。

## 数据库

先创建一个空库并显式设置连接串：

```text
createdb -h 127.0.0.1 -p 5433 -U postgres storecheck
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck
```

根目录 `alembic.ini` 与本目录 `alembic.ini` 都指向同一份 `migrations/`；在 `storecheck/` 下运行 `.venv/Scripts/alembic upgrade head` 或从仓库根目录运行 `alembic upgrade head` 均可。应用首次启动时读取 `app/seed_data.json`，在空库中写入 600 条记录；删除数据库或清空 `inspections` 后重启即可重建。

`scripts/seed.mjs` 是数据生成器，固定 `SEED=20261224`，输出 `app/seed_data.json`。不要手改生成 JSON。

## 安装与启动

从仓库根目录执行离线引导脚本（它会创建 `storecheck/.venv`、从 `offline/wheels` 安装 Python 依赖、从 `offline/npm-cache` 离线安装前端依赖并构建）：

```text
PYTHON=/path/to/python3.13.14 bash offline/bootstrap.sh
cd storecheck
.venv/Scripts/alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --port 8220
```

等价的手动离线命令（不访问 PyPI/npm registry）：

```text
python -m venv .venv
.venv/Scripts/python -m pip install --no-index --find-links ../offline/wheels -r requirements-dev.txt
mkdir -p ../.offline/npm-cache
cp -R ../offline/npm-cache/_cacache ../.offline/npm-cache/_cacache
npm --prefix web ci --offline --cache ../.offline/npm-cache --no-audit --no-fund
npm --prefix web run build
```

POSIX 环境把 `.venv/Scripts/python` 换成 `.venv/bin/python`。`offline/bootstrap.sh` 是可复跑的；`verifier/run.sh` 会在 `.venv` 或 `node_modules` 缺失时自动调用它。启动后访问 `http://127.0.0.1:8220`，API 文档在 `/docs`。

开发模式可分两个终端：后端仍用上面的 uvicorn；`npm --prefix web run dev` 启动 Vite 5173，代理 `/api` 到 8220。

## 测试

```text
.venv/Scripts/python -m pytest tests
npm --prefix web test
```

自带冒烟测试只覆盖基础可运行性。完整验收器见仓库根目录 `verifier/`。

## 演示登录

登录接口与提交巡检使用本地演示店长：账号 `duty_manager`、口令 `storecheck-demo`。它们不是生产凭证，可用 `STORECHECK_MANAGER_USERNAME` / `STORECHECK_MANAGER_PASSWORD` / `STORECHECK_MANAGER_NAME` 覆盖。数据与人员均为合成。
