# Agent 工作约定

本仓库是工作流发布包，不是正在运行的旅行目录。`templates/旅行状态.example.json` 的 `planned` 状态不得擅自改为 `active`。

执行任务前先读 `docs/WORKFLOW.md`、`docs/STATE_AND_ARCHIVE.md`、`policies/ROUTE.md`、`policies/EDITORIAL.md`、`templates/日志模板.md`（驻留日）、`templates/行程日日志模板.md`（行程日）和目标柜 `PROJECT_ROOT` 的 `旅行状态.json`、`目录.md`、当前路线总纲、最近一篇主日志；多趟项目按状态 `project_root_relative`（主线 `../../`、城市特辑 `../../../`）另读 `闭环台账.md`，主线核对活跃闭环、城市特辑核对本柜 ID 在城市特辑清单。以用户给定的工作目录为准，不假定 `F:` 盘存在。

若 `journey_status` 不是 `active`，直接报告状态。城市特辑（`journey_track: side`）只在用户发任务时启动，不得被定时任务推进。若北京时间当日已经完整归档，不生成第二篇。仅执行 `next_five_anchors` 的第一项。写完全部文件并核验通过后才推进状态；失败时保留原状态并报告明确阻断。

统计、史实、地图、照片须有来源。规划草案和批准文本分开，不能把图片写成实时观察。模拟驾驶和观察必须明示。每天只有一处住宿聚落，离开已关闭县域后不自动折返。

发布到 GitHub 时，不把运行目录下的第三方媒体、网页副本、个人资料、凭据或会不断变动的真实旅行状态并入本发布包。需要共享实际旅程时，另做逐项审核的资料包。
