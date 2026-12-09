---
id: deploy-app-rolling
title: "标准化应用滚动发布脚本"
summary: "对传统虚拟机托管服务执行分组滚动升级、健康探针检查与失败自动回滚。"
tags:
  - deploy
  - rolling-update
  - change
owner: "应用交付团队"
status: active
updated_at: 2026-12-07
visibility: internal
allowed_groups: []

purpose: "替代手工 SSH 发布，通过 serial 分批下线旧实例、更新制品并验证 /healthz 后切回流量。"
target_env:
  - dev
  - staging
  - prod
risk_level: change
parameters:
  - name: app_name
    type: string
    required: true
    default: ""
    description: "应用服务标识"
  - name: artifact_version
    type: string
    required: true
    default: ""
    description: "制品版本号"
  - name: batch_size
    type: string
    required: false
    default: "25%"
    description: "每批滚动更新比例"
example_command: "ansible-playbook -i inventory/staging playbooks/deploy-app-rolling.yml -e app_name=order-api -e artifact_version=1.4.2"
prerequisites:
  - "制品已上传至内部制品库"
  - "目标服务已暴露 /healthz 健康检查端点"
idempotent: true
repo_url: "TODO: 内部 GitLab Ansible 仓库地址"
playbook: "playbooks/deploy-app-rolling.yml"
limitations:
  - "生产环境执行需在 GitLab CI 审批流中触发，不建议本地直接运行"
---

## 回滚机制

若单批实例在 60 秒内未通过 `/healthz` 检查，Playbook 会中止后续批次并自动恢复上一版本软链接。
