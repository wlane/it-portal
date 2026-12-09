---
id: openshift
title: "Red Hat OpenShift Container Platform"
summary: "企业级私有云 Kubernetes 平台，提供严格安全隔离（SCC）、内置 Route 与合规审计能力。"
tags:
  - openshift
  - ocp
  - private-cloud
  - compliance
owner: "容器平台团队"
status: active
updated_at: 2026-12-08
visibility: internal
allowed_groups: []

platform_name: "Red Hat OpenShift (OCP)"
vendor: "Red Hat"
version: "TODO: 补充实际 OCP 版本（例如 4.14 / 4.16）"
regions:
  - "TODO: 内网主数据中心（例如 DC1 / DC2）"
cluster_request: "TODO: 通过内部工单系统申请 Project/Namespace（需关联应用 CMDB 编号）"
namespace_quota: "默认 4 vCPU / 8 GiB 内存 / 50 GiB 存储（可提单扩容）"
ingress: "OpenShift Router (HAProxy)，自动分配 *.TODO_INTERNAL_OCP_DOMAIN"
storage: "TODO: 内部块存储 / Ceph RBD (ReadWriteOnce) 与 CephFS (ReadWriteMany)"
autoscaling: "支持 HPA；节点池扩容需联系平台团队评估物理资源"
gpu: "TODO: 确认是否已配置 NVIDIA GPU Operator 节点池"
observability: "内置 OpenShift Monitoring (Prometheus/Alertmanager) + 统一日志转发至 Loki"
backup: "TODO: 补充 Velero / OADP 备份策略"
cost_notes: "私有云资源池按部门配额分摊，无按量公有云账单"
limitations:
  - "强制启用 restricted-v2 SCC：容器不得以 root UID 运行，不可监听 <1024 特权端口"
  - "仅允许拉取内部 Harbor 仓库镜像"
cli_login_command: "oc login https://api.TODO_OCP_CLUSTER_DOMAIN:6443"
applicable_scenarios:
  - "核心交易、内网强合规与金融级安全隔离应用"
  - "需要内置 BuildConfig / ImageStream / Route 的传统企业服务"
---

## 研发接入要点

1. 确保容器镜像使用非 root 用户（参考 `nginx-base`、`python-312-slim` 基线镜像）。
2. 如需暴露外部访问，优先创建 `Route` 或标准 `Ingress` 资源。
