---
id: example-ansible
title: "示例 Ansible 脚本名称"
summary: "一句话描述脚本用途"
tags:
  - automation
owner: "TODO: 负责团队/联系人"
status: active # active | beta | deprecated | planned
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

purpose: "详细说明脚本解决什么运维问题"
target_env:
  - dev
  - staging
risk_level: readonly # readonly | change | destructive
parameters:
  - name: target_hosts
    type: string
    required: true
    default: ""
    description: "目标主机组名称"
example_command: "ansible-playbook -i inventory/dev playbooks/example.yml -e target_hosts=app"
prerequisites:
  - "Ansible >= 2.15"
  - "目标主机已配置 SSH 免密或堡垒机通道"
idempotent: true
repo_url: "TODO: GitLab 仓库地址"
playbook: "playbooks/example.yml"
limitations:
  - "TODO: 列出执行限制"
---

## 操作步骤与注意事项

在此补充 Markdown 说明。
