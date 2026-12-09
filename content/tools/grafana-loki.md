---
id: grafana-loki
title: "Grafana + Loki 统一监控与日志平台"
summary: "聚合全平台 Kubernetes 指标、应用日志与告警面板的统一可观测性入口。"
tags:
  - grafana
  - loki
  - prometheus
  - monitoring
  - logging
owner: "SRE 稳定性团队"
status: active
updated_at: 2026-12-07
visibility: internal
allowed_groups: []

category: monitoring
purpose: "为研发提供实时 Pod 指标监控、业务日志检索（LogQL）与告警规则自助查看。"
entry_url: "TODO: 内部 Grafana 入口 URL"
use_cases:
  - "排查线上服务 5xx 报错与慢请求日志"
  - "查看应用 CPU、内存、GC 与 QPS 趋势"
  - "配置团队钉钉/企微/飞书告警通知路由"
access_request: "TODO: 联系 SRE 值班或提交工单申请对应业务域只读/编辑视图"
limitations:
  - "Loki 热日志默认保留 14 天，历史归档日志需走冷存储查询"
  - "单次 LogQL 查询时间跨度建议不超过 24 小时"
docs_url: "TODO: LogQL 查询与仪表盘使用指南链接"
---

## 常用日志检索技巧

在 Explore 中选择 `Loki` 数据源，按 `namespace` 和 `app` 标签过滤，避免全量正则扫描。
