# 运维服务门户（Internal Ops Portal）

面向公司内部研发人员的运维服务自助门户，采用 **Python 3.14 + Flask 3.x + Jinja2 + Bootstrap 5（本地静态资源）** 构建，部署于公司内网。

---

## 1. 核心特性

- **一文件一内容**：所有服务条目由 `content/*/*.md`（YAML Front Matter + Markdown 正文）驱动，新增条目无需修改任何路由或页面代码。
- **启动/CI 强校验**：基于 Pydantic v2 校验必填字段、枚举值、日期和 ID 唯一性，提供 `flask content validate` 命令。
- **可插拔仓库与认证**：预留 `ContentRepository` 与 `AuthProvider` 接口；当前 `AUTH_MODE=none` 仅限内网访问，未来可无痛切换 `OIDC/SSO`。
- **无外部依赖**：Bootstrap 5 静态资源内置于 `app/static/vendor/bootstrap/`，不依赖任何外部 CDN、字体或统计脚本。

---

## 2. 本地运行与测试

### 环境准备

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 内容校验与启动

```bash
# 设置 Flask 入口
export FLASK_APP=wsgi:app   # PowerShell: $env:FLASK_APP = "wsgi:app"

# 1. 校验所有内容文件（CI 必跑）
flask content validate

# 2. 运行 pytest 单元测试
pytest -v

# 3. 本地开发调试启动
flask run --host=127.0.0.1 --port=5000
```

> 生产环境请勿使用 `flask run`，请使用下方的 Gunicorn + Nginx + Docker 部署。

---

## 3. 新增内容流程（无需改动代码）

### 方式一：直接新增 Markdown 文件

1. 从 `content/_templates/` 复制对应模板：
   - 容器镜像：`content/_templates/image.md` → `content/images/<id>.md`
   - Ansible 脚本：`content/_templates/ansible.md` → `content/ansible/<id>.md`
   - Kubernetes 平台：`content/_templates/platform.md` → `content/platforms/<id>.md`
   - 工具平台：`content/_templates/tool.md` → `content/tools/<id>.md`
2. 修改 YAML Front Matter 中的 `id`（全局唯一 slug）及各字段，补充正文 Markdown 说明。
3. 执行 `flask content validate` 确认校验通过。
4. 重启服务（或重新构建容器镜像）后，列表页、详情页与全局搜索自动生效。

### 方式二：通过 Excel 批量导入生成 `.md`（无数据库、无状态）

1. 访问门户页面 `/import`（左侧导航「Excel 批量导入」），点击下载标准 Excel 模板（`ops-portal-content-template.xlsx`）。
2. 在 `images` / `ansible` / `platforms` / `tools` 对应 Sheet 中批量填写条目。
3. 上传 `.xlsx` 文件，服务端在内存中完成 Pydantic 校验；通过后自动下载 `content-bundle.zip`（包含标准的 `content/<type>/<id>.md`）。
4. 将解压后的 `.md` 文件提交到 Git 仓库，执行 `flask content validate` 后发布。

Excel 中标为必填的字段不能省略，包括所有分类的 `status` 和 Ansible 的 `tags`。未修改的第 3 行示例也会导入，不需要时请删除。默认禁止覆盖；勾选允许覆盖后，只能更新同分类、同 ID 且原文件名为 `<id>.md` 的条目。跨分类重名、目标文件被其他 ID 占用或工作簿内 ID 重复时不生成 ZIP。

### 搜索与筛选

顶部搜索框支持 `/` 聚焦、`Esc` 关闭建议，最多展示 8 条。`/api/search` 可传正整数 `limit` 限制返回条数，未传时返回全部匹配项，`count` 始终表示匹配总数。内容加载时生成搜索索引，按更新时间降序、标题升序排列。

`/catalog` 和 `/api/search` 的 `type` 可留空或填写 `images`、`ansible`、`platforms`、`tools`，其他值返回 HTTP 400。API 支持跨分类的 `q` 和 `status`；`platform`、`arch` 仅匹配镜像，`risk_level`、`target_env` 仅匹配 Ansible，`category` 仅匹配工具。多个条件同时生效，分类冲突时返回空列表。

---

## 4. Docker 与 Nginx 部署

### 单容器构建验证

```bash
docker build -t it-portal:latest .
docker run --rm -p 8000:8000 -e SECRET_KEY="replace-me" it-portal:latest
```

### Gunicorn + Nginx 编排

```bash
cp .env.example .env  # 仅首次部署，已有 .env 时请勿覆盖
# 编辑 .env 中的 SECRET_KEY、AUTH_MODE、PORTAL_ENV 等配置
docker compose up -d --build
```

Compose 的 web 服务从项目根目录的 `.env` 读取运行配置；修改后执行 `docker compose up -d` 应用更新。环境文件不打入镜像。

访问地址：`http://<内网服务器地址>:8080`  
健康检查：`/healthz`（存活）与 `/readyz`（内容仓库就绪）。

---

## 5. 认证模式（none / local / ldap / oidc）

业务路由仅依赖 `g.user` / `current_user` 与 `@login_required`，不耦合具体认证实现。通过 `AUTH_MODE` 环境变量切换：

1. **`AUTH_MODE=none`**（默认）：内网免登录直接访问。
2. **`AUTH_MODE=local`（本地普通账号）**：
   - 使用 `flask auth hash-password` 生成密码哈希（不存放明文密码）。
   - 通过 `LOCAL_USERS_FILE`（挂载 JSON 文件）或 `LOCAL_USERS_JSON` 注入用户列表，支持 `"role": "admin"` 或 `"user"`（默认 `"user"`）：
     ```json
     {"users": [{"username": "ops", "password_hash": "scrypt:...", "display_name": "运维管理员", "role": "admin", "groups": ["ops"]}]}
     ```
3. **`AUTH_MODE=ldap`（公司 LDAP / AD）**：
   - 配置 `LDAP_SERVER`、`LDAP_PORT`、`LDAP_BASE_DN`、`LDAP_BIND_DN`、`LDAP_BIND_PASSWORD`、`LDAP_USER_FILTER`（或 `LDAP_USER_DN_TEMPLATE`）。
   - 可选开启 `LDAP_ALLOW_LOCAL_FALLBACK=true`，在 LDAP 异常时允许本地应急账号登录。
4. **`AUTH_MODE=oidc`（OIDC/SSO 骨架）**：
   - 在 `app/auth/providers.py` 中完善 `OIDCAuthProvider.login_url` 与 `handle_callback`，并注入 `OIDC_ISSUER`、`OIDC_CLIENT_ID`、`OIDC_CLIENT_SECRET`、`OIDC_REDIRECT_URI`。

### 角色与权限（admin / 普通用户）
- **admin**：可访问「Excel 批量导入」（`/import`、`/import/template`）新增或批量生成内容。
- **普通用户（user）**：可浏览所有服务目录、搜索、对比与支持页面；页面隐藏新增内容入口，直接访问 `/import` 返回 `403`。
- 管理员判定方式：本地账号可在 JSON 中指定 `"role": "admin"`；LDAP / OIDC / 本地账号均可通过环境变量 `ADMIN_USERS`（逗号分隔用户名）或 `ADMIN_GROUPS`（逗号分隔组名）授予管理员权限；`AUTH_MODE=none` 时可通过 `NONE_AUTH_ROLE=user|admin` 控制默认角色。

---

## 6. TODO 清单（待补充真实内网信息）

- [ ] **SKS 平台信息**（`content/platforms/sks.md`）：补充 SKS 实际全称、厂商/自研团队、Kubernetes 版本、区域、配额、Ingress、存储、CLI 登录命令。
- [ ] **OpenShift / AKS 细节**（`content/platforms/openshift.md`, `aks.md`）：补充真实版本、机房/Region、集群 API 域名与工单申请链接。
- [ ] **容器镜像仓库**（`content/images/*.md`）：将 `TODO: 内部 Harbor Registry 域名`、`digest`、`pull_command` 替换为真实 Harbor 域名与镜像摘要。
- [ ] **Ansible 仓库地址**（`content/ansible/*.md`）：补充内部 GitLab Ansible 仓库 URL。
- [ ] **工具平台入口与文档**（`content/tools/*.md`）：补充 Harbor、GitLab、Grafana/Loki、Vault 的真实内网 URL、文档链接及权限工单入口。
- [ ] **支持与值班信息**（`app/templates/main/support.html` & `content/categories.yaml`）：补充内部工单系统 URL、IM 值班群与 On-Call 联系方式。
- [ ] **生产密钥**：部署时通过环境变量/Secret 注入强随机 `SECRET_KEY`，勿使用默认值。
