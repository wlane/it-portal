---
id: example-platform
title: "示例 Kubernetes 平台"
summary: "一句话描述平台定位"
tags:
  - kubernetes
owner: "TODO: 平台团队/联系人"
status: active # active | beta | deprecated | planned
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

platform_name: "示例平台全称"
vendor: "厂商名称"
version: "TODO: 实际版本号"
regions:
  - "TODO: 可用区域"
cluster_request: "TODO: 集群或命名空间申请入口"
namespace_quota: "TODO: 默认 CPU/内存/存储配额"
ingress: "TODO: Ingress Controller 类型与域名后缀"
storage: "TODO: 默认 StorageClass 与卷模式"
autoscaling: "TODO: HPA / Cluster Autoscaler / Karpenter 说明"
gpu: "TODO: GPU 节点池与驱动支持说明"
observability: "TODO: 日志采集与 Prometheus 监控接入方式"
backup: "TODO: Velero 或快照备份策略"
cost_notes: "TODO: 计费与成本分摊说明"
limitations:
  - "TODO: 平台限制说明"
cli_login_command: "TODO: CLI 登录命令"
applicable_scenarios:
  - "适合部署常规无状态微服务"
---

## 接入指南

在此补充平台接入与最佳实践说明。
