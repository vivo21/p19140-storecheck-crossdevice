# 离线依赖与安装

此目录是 StoreCheck 题包的自包含依赖方案，安装、构建、测试均不访问公网。

## 内容

- `wheels/`：Python 3.13.14 / Windows x86_64 的 32 个二进制 wheel，覆盖 `storecheck/requirements.txt` 与 `requirements-dev.txt`（含 FastAPI、SQLAlchemy、Alembic、Pillow、psycopg、pytest、httpx、Playwright）。
- `npm-cache/_cacache/`：由 `storecheck/web/package-lock.json` 精确生成、只包含该锁文件依赖的 npm 缓存（370 个文件，约 19.7MB），供 `npm ci --offline` 使用。

Python 与 Node 运行时本身由宿主机提供（实测 Python 3.13.14、Node 22.23.4、npm 10.9.9、PostgreSQL 17.6）。运行时安装包均从本目录读取，不请求 PyPI 或 npm registry。

## 一条命令安装

在仓库根目录执行：

```text
PYTHON=/path/to/python3.13.14 bash offline/bootstrap.sh
```

Windows Git Bash 把 `PYTHON` 设成 Python 3.13.14 的 POSIX 风格路径，或直接设置到 PATH 后省略该变量。`bootstrap.sh` 执行：

1. `python -m venv` 创建/复用 `storecheck/.venv`；
2. `pip install --no-index --find-links offline/wheels -r requirements-dev.txt`；
3. 把 npm 缓存复制到被 `.gitignore` 忽略的 `.offline/npm-cache`；
4. `npm ci --offline --cache .offline/npm-cache`；
5. `npm run build`。

## 等价的手动离线命令

在仓库根目录：

```text
cd storecheck
python -m venv .venv
.venv/Scripts/python -m pip install --no-index --find-links ../offline/wheels -r requirements-dev.txt
mkdir -p ../.offline/npm-cache
cp -R ../offline/npm-cache/_cacache ../.offline/npm-cache/_cacache
npm --prefix web ci --offline --cache ../.offline/npm-cache --no-audit --no-fund
npm --prefix web run build
```

POSIX 环境把 `.venv/Scripts/python` 换成 `.venv/bin/python`，把 `../offline/wheels` 与 `../.offline/npm-cache` 按实际路径使用即可。`verifier/run.sh` 在 `.venv` 或 `node_modules` 缺失时会自动调用本目录的 `bootstrap.sh`。

## 已验证的离线证据

在只使用本目录作为 Python/npm 包源、显式禁止 registry 访问的干净克隆上，安装、基线、参考解、替代解、规避与 25 例测试均实跑；原始日志与命令在 `evidence/offline/` 和 `EVIDENCE.md`。Playwright 的 Edge 浏览器使用宿主机已安装的 Microsoft Edge，不下载浏览器二进制。
