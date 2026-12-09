---
id: cleanup-stale-pv
title: "清理游离持久化卷与过期容器缓存"
summary: "高危操作：清理已释放但未回收的存储卷数据与超过 30 天的本地镜像缓存。"
tags:
  - cleanup
  - storage
  - destructive
owner: "SRE 稳定性团队"
status: active
updated_at: 2026-12-04
visibility: internal
allowed_groups: []

purpose: "当测试或预发节点磁盘告急时，批量清理处于 Released 状态且无保留标签的残留卷。"
target_env:
  - dev
  - staging
risk_level: destructive
parameters:
  - name: dry_run
    type: bool
    required: true
    default: "true"
    description: "强烈建议首次设为 true 仅预览待删除列表"
  - name: retain_days
    type: int
    required: false
    default: "30"
    description: "镜像缓存保留天数"
example_command: "ansible-playbook -i inventory/staging playbooks/cleanup-stale-pv.yml -e dry_run=true"
prerequisites:
  - "必须先执行一次 dry_run=true 确认删除清单"
  - "需提前完成重要数据快照备份"
idempotent: false
repo_url: "TODO: 内部 GitLab Ansible 仓库地址"
playbook: "playbooks/cleanup-stale-pv.yml"
limitations:
  - "禁止在 prod 生产环境直接执行"
  - "数据一旦清理不可恢复，非幂等操作"
---

## 安全执行流程

1. 先使用 `-e dry_run=true` 打印所有待清理目标。
2. 经平台负责人确认清单后，再提交变更单并设置 `dry_run=false`。
