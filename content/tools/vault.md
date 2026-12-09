---
id: vault
title: "HashiCorp Vault 密钥管理平台"
summary: "集中管理数据库凭据、API Token 与 TLS 证书，消除代码与配置文件中的明文密钥。"
tags:
  - vault
  - secrets
  - security
owner: "安全与基础架构团队"
status: active
updated_at: 2026-12-06
visibility: internal
allowed_groups: []

category: secrets
purpose: "提供动态凭据签发、静态 KV 密钥托管、K8s External Secrets 同步及完整访问审计。"
entry_url: "TODO: 内部 Vault UI 入口 URL"
use_cases:
  - "Kubernetes Pod 通过 External Secrets Operator 自动挂载密钥"
  - "CI/CD 流水线动态获取短期部署凭据"
  - "统一托管与轮转内部服务证书"
access_request: "TODO: 申请业务 Secret Path 与 AppRole/K8s Auth 绑定需经安全团队审批"
limitations:
  - "严禁将 Root Token 或长期高权限 Token 下发给业务应用"
  - "密钥变更后需注意应用侧热加载或重启策略"
docs_url: "TODO: 内部 Vault 接入文档链接"
---

## K8s 接入方式

推荐通过 `ExternalSecret` CRD 将 Vault 路径自动同步为命名空间内的 Kubernetes `Secret`，业务代码无需引入 Vault SDK。
