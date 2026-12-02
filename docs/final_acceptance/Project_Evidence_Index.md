# 三项目工程证据索引

> 用途：面试/评审时从结论快速下钻到原始证据。所有数值类型均按
> `SPICE / 行为模型 / 软件测试 / EDA / 理论计算 / 导入数据 / 实测(0)` 标注。

## 1. PowerLab

| # | 指标/结论 | 数值 | 类型 | 证据路径 | 状态 |
|---|---|---|---|---|---|
| P1 | 12 V→5 V/2 A Buck 效率 | 94.8808% | SPICE | `PowerLab/docs/evidence/hardware_audit_20261202_163313_396f00af/audit_report.json` | 已复现 |
| P2 | 输出纹波 | 10.122 mVpp | SPICE | 同上 `output_voltage_ripple_vpp` | 已复现 |
| P3 | 软启动过冲 | 0.457982% | SPICE | 同上 `soft_start_overshoot_percent` | 已复现 |
| P4 | 功率平衡 | 残差 −0.0387 W / −0.367% | SPICE | 同上 `residual_w` | 已标注 |
| P5 | 负载阶跃 1→2 A（660 µF） | 0.2031 V（限 0.30 V） | SPICE | `PowerLab/docs/evidence/hardware_loop_20261202_155634_cc48637c/load_step_results.json` | PASS |
| P6 | 相位裕度 | 59.99° | 平均模型 | `PowerLab/docs/Loop_Stability_Report.md` | PASS |
| P7 | 容差/温度扫描 | 13 组，最低 PM 51.10° | 平均模型 + SPICE 角点 | `PowerLab/docs/evidence/hardware_loop_20261202_155634_cc48637c/tolerance_sensitivity.csv` | PASS |
| P8 | 85 °C 效率 / 结温 | 92.08% / Q1 86.3 °C、D1 109.0 °C | 一维热模型 | `PowerLab/docs/Thermal_Analysis.md` | 未实测 |
| P9 | BOM / 降额 | 22 位号，11/11 降额 | 工程选型 | `PowerLab/hardware/BOM.xlsx` | 理论 |
| P10 | PCB EDA | ERC 0 / DRC 0 / 0 未连接 | EDA | `PowerLab/hardware/kicad/erc_report.rpt`、`drc_report.rpt` | 已检查 |
| P11 | 同步 vs 非同步 | 97.10% vs 93.57%（+3.53 pp） | 行为级 SPICE | `PowerLab/docs/Automotive_Power_Research.md` | 仿真 |
| P12 | DFMEA | 16 项，最高 RPN 252 | 工程分析 | `PowerLab/docs/DFMEA.xlsx` | 已完成 |

## 2. BatteryLab

| # | 指标/结论 | 数值 | 类型 | 证据路径 | 状态 |
|---|---|---|---|---|---|
| B1 | 芯片引脚核查 | 58 项，0 不一致 | 网表/数据手册 | `BatteryLab/docs/stage2/01_Chip_Pin_Verification_Matrix.md` | 已复跑 |
| B2 | 两套四层 PCB | 100.1×72.1 mm，620 tracks / 96 vias | EDA | `BatteryLab/hardware/eda/*/release/*.kicad_pcb` | 已检查 |
| B3 | ERC/DRC | 0 error / 0 unconnected；各 1+4 警告 | EDA | `BatteryLab/hardware/eda/*/release/erc.json`、`drc.json` | 保留告警 |
| B4 | 单端网络 | V2 12 个 | 网表 | `BatteryLab/docs/stage2/10_Blocking_Defect_Repair_Record.md` | 已定位 |
| B5 | V3 修复 | isolated 12→0 | EDA | `BatteryLab/hardware/eda/BatteryLab_*_V3/release/erc.json` | 原理图修复 |
| B6 | 电压/电流误差预算 | 3.837 mV / 6.666 mA | 解析 + Monte Carlo | `BatteryLab/docs/stage2/03_Analog_Accuracy_Report.md` | 有假设 |
| B7 | 保护时序 | 独立 0.871 µs / 系统 119.8 µs | SPICE + 数据手册 | `BatteryLab/docs/stage2/02_Datasheet_Comparison.md` | 不可混用 |
| B8 | CC-CV 效率 | 98.01% 功率级；94.16→95.21% | SPICE | `BatteryLab/docs/stage2/04_Derating_and_Thermal_Report.md` | 仿真 |
| B9 | 被动均衡 | 压差收敛 91.95%，峰值 59.93 °C | 行为模型/一维热 | 同上 | 未实测 |
| B10 | BOM/替代料 | 59 行、15 项替代 | 工程选型 | `BatteryLab/hardware/BOM_BatteryLab_Stage2.xlsx` | 未认定 |
| B11 | DFMEA | 17 项，11 项注入 | 工程分析 | `BatteryLab/docs/DFMEA.xlsx` | 已完成 |
| B12 | 单板测试大纲 | 24 项（12+12） | 文档 | `BatteryLab/docs/stage2/07_Board_Test_Plan.md` | 待硬件 |

## 3. TestLab

| # | 指标/结论 | 数值 | 类型 | 证据路径 | 状态 |
|---|---|---|---|---|---|
| T1 | 软件测试 | 568 passed | 软件测试 | `pytest` 输出；`TestLab/tests/` | 已跑 |
| T2 | DUT/需求/用例 | 3 / 40 / 55（20 参数化） | 配置 | `TestLab/configs/duts/`、`configs/requirements.yaml` | 已加载 |
| T3 | 执行记录 | 94 条：78/4/12 | 行为模型/导入/阻塞 | `TestLab/reports/stage2/stage2_v3_20261202/executions.jsonl` | 已跑 |
| T4 | 通过率 | 95.12% | 复算 | 同上 `summary.json` | 一致 |
| T5 | 覆盖率 | 70.00% / 可执行 100% | 复算 | 同上 | 一致 |
| T6 | PowerLab FAIL | 4 条动态 | 行为模型 | `executions.jsonl` + `configs/known_issues.yaml` | 保留 |
| T7 | 硬件 BLOCKED | 12 条 | 无样机 | `executions.jsonl` | 未执行 |
| T8 | 可靠性 | 10/10 实验，11 次注入，42=42 | 仿真/软件 | `TestLab/results/reliability_*`（本地归档） | 已跑 |
| T9 | 不确定度 | 电压 U95 0.12%，电流 1.16%，温度 5.18% | 虚拟规格 | `TestLab/docs/Measurement_Uncertainty.md` | 非实测 |
| T10 | 追溯表 | 40 需求 × 55 用例 | 软件 | `TestLab/docs/Requirement_Traceability.xlsx` | 已生成 |
| T11 | DFMEA 映射 | 需求↔DFMEA↔执行 | 软件 | `TestLab/docs/DFMEA_Test_Mapping.xlsx` | 已生成 |
| T12 | HTML 报告 | 实际运行数据 | 软件 | `TestLab/reports/stage2/stage2_v3_20261202/report.html` | 已生成 |

## 4. 证据分层规则

- **SPICE**：ngspice 数值解，含收敛与功率平衡检查；
- **行为模型**：统一 DUT 数学行为，不代表器件级开关细节；
- **导入数据**：BatteryLab 仿真/计算结果，必须带 `source_file`；
- **EDA**：KiCad ERC/DRC/网表；
- **软件测试**：pytest；
- **实测**：**0 项**。

## 5. 第三阶段续作新增证据（2026-12-02）

| 证据 | 路径 | 类型 |
|---|---|---|
| KiCad 10 API 回归 | `BatteryLab/docs/stage2/kicad_api_regression.json` | EDA |
| V3 收尾与 HIDRV 冲突几何 | `BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md` §4 | EDA |
| V3 BOM / 降额 | `BatteryLab/hardware/BOM_BatteryLab_Stage2.xlsx`、`BatteryLab/hardware/Derating_Analysis.csv` | 解析 |
| 动态优化与电容扫描 | `PowerLab/docs/Dynamic_Optimization_Report.md` | SPICE |
| 同步 Buck 收敛排查 | `PowerLab/docs/Synchronous_Buck_Debug_Report.md` | BLOCKED |
| 版本/工况矩阵 | `final_acceptance/Design_Version_and_Condition_Matrix.xlsx` | 交叉核对 |
| 缺陷关闭矩阵 | `final_acceptance/Defect_Closure_Matrix.xlsx` | 交叉核对 |
| TestLab V3 回归 | `TestLab/reports/stage2/stage2_v3_20261202/` | 虚拟仪器/软件 |

> 每个结论必须同时给出：run_id（或文档章节）+ 原始文件 + 数据性质；缺一不可。
> 注：小体积原始证据（审计/环路 JSON、CSV、Bode/对比图）已同步到
> `PowerLab/docs/evidence/` 与 `TestLab/reports/stage2/stage2_v3_20261202/`，可在公开仓库直接查看；
> `*/results/...` 为本地完整运行产物（含 63–77 MB 波形与本机路径），按 `.gitignore` 不随仓库分发，
> 按各项目 README 的复现命令在本地重新生成，索引见 `docs/raw_archive_index.csv`。
