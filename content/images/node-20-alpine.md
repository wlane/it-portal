---
id: node-20-alpine
title: "Node.js 20 LTS Alpine 前端构建镜像"
summary: "用于前端静态资源构建与轻量 SSR 服务运行的 Node 20 LTS 镜像。"
tags:
  - "20.18.1-alpine"
  - "20-lts"
  - nodejs
  - frontend
owner: "研发效能团队"
status: beta
updated_at: 2026-12-03
visibility: internal
allowed_groups: []

registry: "TODO: 内部 Harbor Registry 域名"
repository: "base/node"
digest: "sha256:TODO_HARBOR_DIGEST_NODE20"
arch:
  - linux/amd64
size: "126 MB"
base_image: "node:20.18.1-alpine3.20"
scan_status: warning
platforms:
  - SKS
  - AKS
pull_command: "docker pull TODO_REGISTRY/base/node:20.18.1-alpine"
usage_notes: "建议仅用于 CI/CD 构建阶段（Builder），静态产物推荐拷贝至 Nginx 基线镜像发布。"
limitations:
  - "当前存在 1 个低危 musl 依赖告警（scan_status: warning），仅推荐用于构建阶段"
  - "暂不提供 linux/arm64 架构"
---

## 构建阶段用法

```dockerfile
FROM TODO_REGISTRY/base/node:20.18.1-alpine AS build
WORKDIR /src
COPY package*.json ./
RUN npm ci --registry=TODO_INTERNAL_NPM_REGISTRY
COPY . .
RUN npm run build
```
