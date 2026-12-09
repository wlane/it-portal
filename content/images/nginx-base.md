---
id: nginx-base
title: "Nginx 非 Root 基线镜像"
summary: "面向静态站点与反向代理的加固版 Nginx 镜像，默认以非特权用户运行。"
tags:
  - "1.27.3-alpine"
  - "1.27-alpine"
  - nginx
  - web
owner: "基础架构与容器团队"
status: active
updated_at: 2026-12-08
visibility: internal
allowed_groups: []

registry: "TODO: 内部 Harbor Registry 域名"
repository: "base/nginx-unprivileged"
digest: "sha256:TODO_HARBOR_DIGEST_NGINX"
arch:
  - linux/amd64
  - linux/arm64
size: "48 MB"
base_image: "nginxinc/nginx-unprivileged:1.27-alpine"
scan_status: passed
platforms:
  - OpenShift
  - SKS
  - AKS
pull_command: "docker pull TODO_REGISTRY/base/nginx-unprivileged:1.27.3-alpine"
usage_notes: "默认监听 8080 端口（非 80），兼容 OpenShift restricted SCC 与非 root 安全策略。"
limitations:
  - "不可使用 80/443 特权端口，请通过 Service/Ingress 映射端口"
  - "禁止在容器内直接写入 /etc/nginx 配置，需通过 ConfigMap 挂载"
---

## Dockerfile 示例

```dockerfile
FROM TODO_REGISTRY/base/nginx-unprivileged:1.27.3-alpine
COPY dist/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 8080
```

## 健康检查建议

建议在 Kubernetes Deployment 中配置 HTTP `GET /healthz` 探针指向 `8080` 端口。
