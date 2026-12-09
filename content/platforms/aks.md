---
id: aks
title: "Azure Kubernetes Service (AKS)"
summary: "公有云托管 Kubernetes 服务，适合弹性伸缩、AI/GPU 算力及云原生外向型业务。"
tags:
  - aks
  - azure
  - cloud
  - gpu
owner: "云平台与容器团队"
status: active
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

platform_name: "Azure Kubernetes Service (AKS)"
vendor: "Microsoft Azure"
version: "TODO: 补充当前托管集群 Kubernetes 版本（例如 1.30.x）"
regions:
  - "TODO: 补充实际 Azure Region（例如 East Asia / China East 2）"
cluster_request: "TODO: 通过云资源工单申请新 Namespace 或独立业务集群"
namespace_quota: "按团队订阅预算分配，默认开发 Namespace 8 vCPU / 16 GiB"
ingress: "Application Gateway Ingress Controller (AGIC) / NGINX Ingress"
storage: "Azure Disk (Managed Premium SSD, RWO) / Azure Files (RWX)"
autoscaling: "支持 HPA 与 Cluster Autoscaler（按节点池自动扩缩）"
gpu: "支持按需挂载 NC/ND 系列 GPU 节点池（需提前提单审批配额）"
observability: "Azure Monitor + 统一接入内部 Grafana/Loki（TODO: 确认采集链路）"
backup: "Azure Backup for AKS / Velero 定时快照"
cost_notes: "按实际节点规格与运行小时计费，建议非生产环境配置夜间自动缩容"
limitations:
  - "公有云出口流量会产生额外费用，大流量制品同步请走内网专线/缓存"
  - "需通过企业专线或内网跳板机访问私有 API Server"
cli_login_command: "az aks get-credentials --resource-group TODO_RG --name TODO_AKS_CLUSTER"
applicable_scenarios:
  - "波峰波谷明显、需要快速弹性扩缩容的业务"
  - "需要按需 GPU 算力的模型推理或批量计算任务"
---

## 接入前准备

1. 确保已开通对应 Azure 订阅的 RBAC 权限。
2. 私有集群需在公司内网 VPN 或跳板机环境下执行 `kubectl`。
