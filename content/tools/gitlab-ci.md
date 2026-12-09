---
id: gitlab-ci
title: "GitLab CI/CD 持续集成与发布"
summary: "代码托管与自动化流水线平台，内置标准化构建、安全扫描与 K8s/Ansible 发布模板。"
tags:
  - gitlab
  - ci-cd
  - pipeline
owner: "研发效能团队"
status: active
updated_at: 2026-12-09
visibility: internal
allowed_groups: []

category: ci_cd
purpose: "统一管理源码仓库、Merge Request 门禁、自动化测试、镜像构建与多环境发布。"
entry_url: "TODO: 内部 GitLab 入口 URL"
use_cases:
  - "代码提交自动触发单测与静态代码扫描"
  - "合并主干后自动构建 Docker 镜像并推送至 Harbor"
  - "生产环境通过人工审批节点触发变更发布"
access_request: "TODO: 新建项目组与 Runner 挂载请提交效能平台工单"
limitations:
  - "共享 Runner 单 Job 超时时间限制为 30 分钟"
  - "生产环境部署 Job 必须配置 protected branch 与手动确认"
docs_url: "TODO: 内部 GitLab CI 模板库文档链接"
---

## 推荐实践

建议直接 `include` 运维团队提供的标准 CI 模板（`TODO: 模板仓库路径`），避免各项目重复编写构建脚本。
