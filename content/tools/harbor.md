---
id: harbor
title: "Harbor 企业级镜像仓库"
summary: "公司内部统一容器镜像与 Helm Chart 仓库，集成 Trivy 漏洞扫描与镜像签名。"
tags:
  - harbor
  - registry
  - container
owner: "基础架构与容器团队"
status: active
updated_at: 2026-12-08
visibility: internal
allowed_groups: []

category: registry
purpose: "提供高可用的容器镜像存储、漏洞自动扫描、Robot 账号管理与跨集群镜像复制。"
entry_url: "TODO: 内部 Harbor Web 入口 URL"
use_cases:
  - "CI/CD 构建后推送业务容器镜像"
  - "Kubernetes 集群拉取经安全扫描的基线镜像"
  - "托管 Helm Chart 私有仓库"
access_request: "TODO: 个人只读权限由 SSO 自动开通；项目推流权限需在工单系统申请 Robot Account"
limitations:
  - "单项目默认存储配额 50 GiB，超限需开启自动清理策略（Tag Retention）"
  - "严禁推送包含明文密钥或超过高危漏洞阈值的镜像至生产项目"
docs_url: "TODO: 内部 Harbor 使用手册链接"
---

## Robot Account 使用建议

流水线推送镜像请务必申请项目级 Robot Account，不要使用个人账号密码写入 CI 变量。
