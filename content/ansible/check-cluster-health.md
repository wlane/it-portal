---
id: check-cluster-health
title: "主机与节点健康巡检脚本"
summary: "只读检查目标主机磁盘、内存、时间同步与容器运行时状态，生成巡检报告。"
tags:
  - healthcheck
  - readonly
  - linux
owner: "SRE 稳定性团队"
status: active
updated_at: 2026-12-08
visibility: internal
allowed_groups: []

purpose: "在发布前或故障排查时快速采集主机资源水位、NTP 偏差与关键守护进程状态。"
target_env:
  - dev
  - staging
  - prod
risk_level: readonly
parameters:
  - name: target_group
    type: string
    required: true
    default: "app_nodes"
    description: "Inventory 中的目标主机组名"
  - name: disk_threshold_pct
    type: int
    required: false
    default: "85"
    description: "磁盘使用率告警阈值百分比"
example_command: "ansible-playbook -i inventory/prod playbooks/check-cluster-health.yml -e target_group=app_nodes"
prerequisites:
  - "Ansible >= 2.15"
  - "具备目标主机只读 SSH 跳板权限"
idempotent: true
repo_url: "TODO: 内部 GitLab Ansible 仓库地址"
playbook: "playbooks/check-cluster-health.yml"
limitations:
  - "仅采集状态，不会自动修复异常进程"
---

## 输出说明

脚本会在终端输出 JSON 摘要，包含各节点 CPU Load、根分区剩余空间及 `containerd`/`crio` 状态。
