# 任务一：历史工程成果审计与复现报告

## 1. 审计基线

- Git 分支：`master`
- Git 提交：`95e85f8ad76c1aff541d0f36ab0bddb1ee80178d`
- 审计运行目录：`results/stage2/stage2_run_20261202_122457_11aae5/audit`
- 说明：所有结果来自既有仿真/计算/EDA 输出，本阶段没有硬件实测。

## 2. 历史指标复现

| 指标 | 复现值 | 单位 | 历史值 | 判定 | 来源类型 | 证据 |
|---|---|---|---|---|---|---|
| 单体电压最坏情况预算（基线） | 30.887 | mV | 30.887 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| 电流最坏情况预算（基线） | 37.736 | mA | 37.736 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| 单体电压最坏情况预算（候选D） | 3.837 | mV | 3.837 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| 电流最坏情况预算（候选D） | 6.666 | mA | 6.666 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| 电压统计 RMSE（校准后，1000组） | 0.875 | mV | 0.873 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| 电流统计 RMSE（校准后，1000组） | 0.841 | mA | 0.840 | REPRODUCED | analytical_model | results/hardening/afe/run_20261126_185349_ef0845/summary.json |
| BQ76922 单体电压精度 @25°C | 5.000 | mV | 5.000 | DATASHEET_REFERENCE | datasheet | references/datasheets/bq76922_datasheet.pdf p.7 |
| BQ76922 单体电压精度 @0-60°C | 10.000 | mV | 10.000 | DATASHEET_REFERENCE | datasheet | references/datasheets/bq76922_datasheet.pdf p.7 |
| BQ76922 电流失调折算（10 mΩ） | 0.760 | mA | 0.760 | DATASHEET_REFERENCE | datasheet | references/datasheets/bq76922_datasheet.pdf p.11-12 |
| 独立保护模型 故障→电流抑制 | 0.871 | µs | 0.871 | REPRODUCED | spice_simulation | results/hardening/protection/run_20261126_185355_962fc1/protection_summary.json |
| 联合系统 故障→电流抑制 | 119.796 | µs | 119.800 | REPRODUCED | spice_simulation | results/hardening/protection/run_20261126_185355_962fc1/protection_summary.json |
| 历史 2.5 ns 伪迹是否被拒绝 | True | bool | True | REPRODUCED | spice_simulation | results/hardening/protection/run_20261126_185355_962fc1/protection_summary.json |
| CC-CV 软启动过冲（10 ms 候选） | 3.642 | % | 3.640 | REPRODUCED | spice_simulation | results/hardening/charging/run_20261126_185404_348b91/summary.json |
| 充电功率级效率（C01） | 98.012 | % | 98.012 | REPRODUCED | spice_simulation | results/stage6/run_stage6_20261126_155156_d5f885/summary.json |
| 联合系统变换器效率（基线→优化） | 95.206 | % | 95.206 | REPRODUCED | spice_simulation | results/hardening/system/run_20261126_185616_e47de7/system_candidate_summary.json |
| 被动均衡压差收敛 | 0.919 | 1 | 0.919 | REPRODUCED | spice_simulation | results/protection/run_protection_20261126_143916_7ed424/summary.json |
| 均衡电阻峰值温度 | 59.931 | °C | 59.930 | REPRODUCED | analytical_model | results/protection/run_protection_20261126_143916_7ed424/summary.json |
| BMS ERC 错误数 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_BMS_V2/release |
| BMS DRC 错误数 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_BMS_V2/release |
| BMS 未连接项 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_BMS_V2/release |
| 充电器 ERC 错误数 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_Charger_V2/release |
| 充电器 DRC 错误数 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_Charger_V2/release |
| 充电器未连接项 | 0 | count | 0 | REPRODUCED | eda_tool | hardware/eda/BatteryLab_Charger_V2/release |
| 芯片引脚核查总数（BMS+充电器） | 58 | count | 58 | REPRODUCED | datasheet | hardware/eda/BatteryLab_BMS_V2/release/pin_mapping_audit.csv; hardware/eda/BatteryLab_Charger_V2/release/pin_mapping_audit.csv |
| 引脚核查不一致数 | 0 | count | 0 | REPRODUCED | datasheet | hardware/eda/BatteryLab_BMS_V2/release/pin_mapping_audit.csv; hardware/eda/BatteryLab_Charger_V2/release/pin_mapping_audit.csv |
| 单端网络数（SINGLE_NODE_NET） | 12 | count | 0 | MISMATCH | eda_tool | BatteryLab_BMS_V2/release/netlist.xml; BatteryLab_Charger_V2/release/netlist.xml |

判定规则：历史值 ±1% 内为 REPRODUCED；超出为 MISMATCH；缺失为 NOT_FOUND。

## 3. 58 项芯片引脚核查

| 板卡 | 核查项数 | 状态分布 | 不一致数 |
|---|---|---|---|
| BMS | 33 | {'MATCH': 30, 'OK_UNCONNECTED': 3} | 0 |
| Charger | 25 | {'MATCH': 25} | 0 |

## 4. ERC / DRC / 未连接项

- BMS：ERC 错误 0 / 警告 59；DRC 错误 0 / 警告 1；未连接 0；原理图一致性 4。
- Charger：ERC 错误 0 / 警告 50；DRC 错误 0 / 警告 1；未连接 0；原理图一致性 4。

## 5. 串数、化学体系与 12.15 V 目标一致性

| 项目 | 数值 |
|---|---|
| 串数 | 3 |
| 化学体系 | lithium_ion (INR18650-20R) |
| 电芯容量基准 | 2.0 Ah（CALCE INR18650-20R；原配置 3.0 Ah 已更正） |
| 12.15 V 折算单体 | 4.0500 V |
| 充电器实际输出 (475k/100k) | 12.0750 V |
| 实际折算单体 | 4.0250 V |
| 相对 12.15 V 偏差 | -0.617 % |
| 低于 OVP 4.25 V | True |
| 低于参考上限 4.20 V | True |
| 结论 | CONSISTENT_WITH_DOCUMENTED_4P05V_TARGET_BUT_DIVIDER_DEVIATES_0P62PCT |

> 12.15 V 目标对应 4.05 V/节；实际 E96 分压 475k/100k 得 12.075 V。4.05 V 不是通用电芯参数，必须随电芯规格书确认。

**关键审计发现**：

- battery_system.yaml 的 reference_cell_capacity_ah 原为 3.0 Ah，与 CALCE INR18650-20R 的 2.0 Ah 不一致，已更正为 2.0 Ah。
- WSL2010 10 mΩ 档 TCR 原记为 75 ppm/°C，Datasheet 30100 为 ±110 ppm/°C，已更正。
- WSL2010R0100FEA 为 F 档 ±1.0%，不是 ±0.5%。
- candidate D 的 3.837 mV/6.666 mA 假设 0.05%/10 ppm Shunt，当前 BOM 无此器件。
- 历史电压基线 30.887 mV 对应 0.1% 绝对容差电阻（BASELINE_HISTORICAL），不是 configs 中 A_original_1pct 标注的 1%。
- BQ76922 直采精度为 ±5 mV@25 °C、±10 mV@0-60 °C，不能把外部前端模型的 3.837 mV 当作 BMS 实测精度。
- 引脚矩阵中 ALERT/CFETOFF/DFETOFF 网名匹配，但网表只有芯片单端节点，实际未引出；58 项“0 不一致”不等于网络完整。
- 严重：BMS U1 的 REGIN 与 BREG 仅互连，未见外部预稳压晶体管或 BAT 供电路径，REG1 LDO 无输入；LD/PACK 检测脚也单端悬空。
- 严重：Charger U2 的 VCC 只有 pin24 单端，CE/ACDRV/BATDRV/STAT1/STAT2/PG 也单端；充电器无供电、无使能、无状态指示、无输入/电池 FET 驱动。
- 两板共 12 个 SINGLE_NODE_NET；ERC 的 isolated_pin_label 警告（BMS 5 条、Charger 7 条）正是这些网络，0 error 不代表可工作。

## 6. 独立保护模型 vs 系统保护延时（禁止混用）

| 口径 | 数值 | 含义 |
|---|---|---|
| 独立功率通路模型 | 0.871 µs | 仅含功率级/驱动/电流钳位，不含 BQ76922 采样、确认与寄存器时序 |
| 联合系统模型 | 119.8 µs | 含 AFE 采样、保护确认与 FET 关断时序，应对外宣传使用此值 |

0.871 µs 是 20 ns 步长下的上限估计，不能写成“BMS 系统 0.871 µs 切断”。

## 7. 审计结论

- 已验证成果：58 项引脚核查、两套 V2 四层 PCB 的 ERC/DRC 0 错误、0 未连接、1000 组容差、保护两级延时、充电/均衡仿真均可复现。
- 待硬件验证：所有精度、温升、保护动作时间、效率与纹波。
- 审计发现的真实缺陷：Shunt 封装档位 TCR 记错（75→110 ppm/°C）；F 档容差为 ±1.0% 而非 ±0.5%；In1 地平面被信号走线开槽；去耦电容距芯片 10-17 mm；47 Ω 电阻功耗达 80% 额定。
