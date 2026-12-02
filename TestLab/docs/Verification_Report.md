# TestLab 第二阶段验证报告

- Run ID：`stage2_v3_20261202`
- 模型版本：unified-dut-model-1.0；配置指纹：`fbf0c48c780fedc3`
- 执行总数：94；PASS 78 / FAIL 4 / BLOCKED 12 / ERROR 0 / SKIP 0
- 通过率：95.12%（PASS/(PASS+FAIL)，ERROR/BLOCKED/SKIP 不计入分母）
- 需求覆盖率：70.00%；可执行需求覆盖率：100.00%

| DUT | 计划用例 | 执行数 | PASS | FAIL | ERROR | BLOCKED |
|---|---|---|---|---|---|---|
| powerlab_buck | 26 | 33 | 23 | 4 | 0 | 6 |
| batterylab_bms | 17 | 45 | 42 | 0 | 0 | 3 |
| batterylab_charger | 12 | 16 | 13 | 0 | 0 | 3 |

## 历史资产审计（升级前基线）

| 资产 | 历史口径 | 本次核对结果 |
|---|---|---|
| SCPI 命令 | 21 条 | 3 台仿真仪器 19 条唯一命令已实测；其余按文档/型号手册待核 |
| 测试用例 | 12 个 | configs/test_cases.yaml 12 个，ID 唯一 |
| 工程检查 | 35 项 | 12 个用例共 23 个限值键 + 状态/数据质量检查；历史 35 为文档口径 |
| 参数扫描 | 39 组 | 负载 11 + 线性 10 + 矩阵 3×6=18，合计 39 |
| 故障注入 | 9 类 | configs/fault_scenarios.yaml 9 个场景 |
| 可靠性实验 | 10 项 | configs/reliability_experiments.yaml 10 个实验 |
| 软件测试 | 557 项 | 基线 557 passed；新增 11 项，本次 568 passed |

审计结论：用例/场景 ID 唯一；BLOCKED 项不产生 PASS；无固定预期输出替代模型输出；
历史 557 项中未发现重复参数组合刷数。覆盖缺口集中在 12 项硬件/设计缺失需求。

## 测试层级

- 软件单元/集成：568 项 pytest（含阶段二 11 项）；
- 模型仿真验证：统一行为模型执行 78 条 PASS（参数化展开）；
- 导入数据：BatteryLab 仿真/计算值，逐条带 source_file；
- 真实硬件：0 项，12 条 BLOCKED，禁止声称已实测。

## 故障注入与可靠性（本次实跑）

- `scripts.reliability_demo`：场景 10/10 实验通过，故障注入 11 次，重试 3 次，恢复率 50%；
- F002/F003/F004/F005/F006/F009 业务 ERROR，F007/F008 业务 FAIL，符合固定预期；
- JSONL 与 SQLite 事件数一致（42=42）；清理 NOT_VERIFIED 2 次并强制停止 1 次。

## 测试通过率与覆盖口径

- 通过率分母只含 PASS+FAIL，BLOCKED/ERROR/SKIP 不计入；
- 覆盖率分母为全部 40 条需求（含仅硬件需求）；可执行覆盖率只统计非纯硬件需求；
- 模型 PASS 不等于硬件 PASS。

## 失败与限制

- FAIL 4 条，均为 PowerLab 动态指标真实超限，保留问题单 ISSUE-PL-001~004；
- BLOCKED 12 条，缺少样机、标准源、恒温槽或设计本身未实现保护；
- 未接入真实仪器；虚拟噪声与注入故障不得当作硬件经验。

HTML 报告：`reports/stage2/stage2_v3_20261202/report.html`；CSV：`reports/stage2/stage2_v3_20261202/executions.csv`。