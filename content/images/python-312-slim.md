---
id: python-312-slim
title: "Python 3.12 Slim 业务基线镜像"
summary: "预置内网 PyPI 镜像源配置与非 root 运行用户的 Python 3.12 基础镜像。"
tags:
  - "3.12.8-slim"
  - "3.12-slim"
  - python
  - flask
owner: "基础架构与容器团队"
status: active
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

registry: "TODO: 内部 Harbor Registry 域名"
repository: "base/python"
digest: "sha256:TODO_HARBOR_DIGEST_PYTHON312"
arch:
  - linux/amd64
  - linux/arm64
size: "142 MB"
base_image: "python:3.12.8-slim-bookworm"
scan_status: passed
platforms:
  - OpenShift
  - SKS
  - AKS
pull_command: "docker pull TODO_REGISTRY/base/python:3.12.8-slim"
usage_notes: "已配置内网 pip 源占位与 tzdata (Asia/Shanghai)，适合 Flask/FastAPI 微服务。"
limitations:
  - "默认不包含 gcc 等编译工具，C 扩展依赖请使用多阶段构建"
  - "生产环境请勿使用 python -m flask run，需使用 Gunicorn"
---

## 多阶段构建示例

```dockerfile
FROM TODO_REGISTRY/base/python:3.12.8-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
```
