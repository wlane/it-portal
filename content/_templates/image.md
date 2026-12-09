---
id: example-image
title: "示例基础镜像名称"
summary: "一句话描述该镜像的适用场景"
tags:
  - base
  - linux
owner: "TODO: 负责团队/联系人"
status: active # active | beta | deprecated | planned
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

registry: "TODO: 内部 Harbor Registry 域名"
repository: "base/example"
digest: "sha256:TODO_REPLACE_WITH_REAL_DIGEST"
arch:
  - linux/amd64
  - linux/arm64
size: "TODO: 例如 85MB"
base_image: "TODO: 例如 debian:bookworm-slim"
scan_status: passed # passed | warning | failed | pending
platforms:
  - OpenShift
  - SKS
  - AKS
pull_command: "docker pull TODO_REGISTRY/base/example:latest"
usage_notes: "简述 Dockerfile FROM 用法与非 root 用户说明"
limitations:
  - "TODO: 列出使用限制或注意事项"
---

## 使用示例

```dockerfile
FROM TODO_REGISTRY/base/example:latest
```
