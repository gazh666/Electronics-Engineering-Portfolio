# TestLab 第二阶段测试规格

> 指标来自 PowerLab / BatteryLab 设计文档与配置；本文件不引入未经来源的限值。

| DUT | 项目 | 输入 | 输出 | 额定电流 | 纹波 | 效率目标 | 证据等级 | 硬件验证 |
|---|---|---|---|---|---|---|---|---|
| batterylab_bms | BatteryLab | 9-12.6 V | 11.1 V (9-12.6) | 2 A | N/A | N/A | project_assumption | 否 |
| batterylab_charger | BatteryLab | 16-20 V | 12.15 V (9-12.75) | 1 A | N/A | N/A | project_assumption | 否 |
| powerlab_buck | PowerLab | 9-16 V | 5 V (4.75-5.25) | 2 A | N/A | N/A | project_assumption | 否 |

## 测试分层

- `model`：统一行为模型计算，只代表模型层通过；
- `imported`：导入其他工程的真实仿真/计算结果，必须带来源文件；
- `blocked` / `hardware`：需要真实样机与仪器，未执行，不得生成 PASS。

需求总数：40；测试条目：55。

## DUT：batterylab_bms（BatteryLab 3S1P BMS 采集保护板（BQ76922））

- 项目：BatteryLab；家族：bms；证据等级：`project_assumption`；硬件验证：否
- 规格来源：`{"evidence_level": "project_assumption", "hardware_verified": false, "spec_files": ["BatteryLab/configs/battery_system.yaml", "BatteryLab/configs/protection_config.yaml", "BatteryLab/configs/afe_config.yaml", "BatteryLab/configs/current_sensing.yaml", "BatteryLab/configs/ntc_config.yaml", "BatteryLab/configs/sensing_tolerances.yaml", "BatteryLab/docs/stage2/03_Analog_Accuracy_Report.md"], "verification_refs": ["BatteryLab/docs/stage2/07_Board_Test_Plan.md", "BatteryLab/docs/stage2/09_Fault_Verification_Report.md", "BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md", "BatteryLab/results/stage2/kicad_api_regression.json", "BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/routing_metrics.json"], "pcb_version": "V3", "pcb_status": "BMS V3: 361 走线 / 63 过孔 / DRC 0 error / 0 unconnected；NOT APPROVED FOR MANUFACTURING"}`
- 输入：`{"min_v": 9.0, "nominal_v": 11.1, "max_v": 12.6}`
- 输出：`{"min_v": 9.0, "nominal_v": 11.1, "max_v": 12.6, "rated_current_a": 2.0, "max_current_a": 4.0}`
- 纹波：`{}`
- 效率：`{}`
- 动态：`{}`
- 保护：`{"series_cells": 3, "cell_overvoltage_trip_v": 4.25, "cell_overvoltage_release_v": 4.15, "cell_undervoltage_trip_v": 2.8, "cell_undervoltage_release_v": 3.0, "charge_overcurrent_trip_a": 1.5, "charge_overcurrent_release_a": 1.3, "discharge_overcurrent_trip_a": 4.0, "discharge_overcurrent_release_a": 3.6, "short_circuit_trip_a": 8.0, "short_circuit_release_a": 6.0, "over_temperature_trip_c": 65.0, "over_temperature_release_c": 55.0, "charge_temperature_min_c": 0.0, "charge_temperature_max_c": 45.0, "discharge_temperature_min_c": -20.0, "discharge_temperature_max_c": 60.0, "delays_s": {"overvoltage": 0.05, "undervoltage": 0.1, "charge_overcurrent": 0.5, "discharge_overcurrent": 0.2, "short_circuit": 0.005, "over_temperature": 2.0}, "source": "BatteryLab/configs/protection_config.yaml"}`
- 热：`{"operating_min_c": -20.0, "operating_max_c": 60.0, "over_temperature_trip_c": 65.0, "max_junction_c": 125.0}`
- 测试限制：`{"cell_voltage_test_points_v": [3.6, 3.8, 4.0], "current_test_points_a": [-2.0, 0.0, 2.0], "ambient_temperature_c": 25.0}`

备注：
- 3.837 mV / 31.979 mA 来自外部前端数学模型，不能写成 BMS 硬件实测精度。
- BQ76922 直采精度只有 Datasheet 值，硬件验证状态 NOT_VERIFIED。
- V2 的 12 个单端网络问题在 V3 已闭环：BMS V3 DRC 0 unconnected、pin audit 0 mismatch（3 项允许悬空）。
- V3 PCB 仅为工程设计原型，未投板、未上电、未来料检验。

## DUT：batterylab_charger（BatteryLab 3S CC-CV 充电板（BQ24610））

- 项目：BatteryLab；家族：charger；证据等级：`project_assumption`；硬件验证：否
- 规格来源：`{"evidence_level": "project_assumption", "hardware_verified": false, "spec_files": ["BatteryLab/configs/charger_config.yaml", "BatteryLab/configs/battery_system.yaml", "BatteryLab/configs/protection_config.yaml", "BatteryLab/docs/52_stage6_baseline_review.md", "BatteryLab/docs/103_system_design_review.md"], "verification_refs": ["BatteryLab/results/stage6", "BatteryLab/docs/stage2/05_PCB_Design_Review.md", "BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md", "BatteryLab/hardware/eda/BatteryLab_Charger_V3/release/unconnected_nets.csv"], "pcb_version": "V3", "pcb_status": "Charger V3: 376 走线 / 58 过孔 / DRC 0 error / 1 unconnected (HIDRV_GATE)；不可投板"}`
- 输入：`{"min_v": 16.0, "nominal_v": 18.0, "max_v": 20.0}`
- 输出：`{"min_v": 9.0, "nominal_v": 12.15, "max_v": 12.75, "rated_current_a": 1.0, "max_current_a": 1.5}`
- 纹波：`{}`
- 效率：`{}`
- 动态：`{}`
- 保护：`{"input_undervoltage_v": 5.0, "input_overvoltage_v": 28.0, "battery_overvoltage_v": null, "charge_overcurrent_a": 1.5, "over_temperature_protection": false, "source": "BatteryLab/configs/charger_config.yaml + BQ24610 Datasheet 输入范围（5-28 V）", "notes": ["BQ24610 输入 UV/OV 为器件工作范围，不是本项目实测保护动作", "电池过压保护阈值未在本工程设计中给出，标 hardware_required"]}`
- 热：`{"operating_min_c": 0.0, "operating_max_c": 45.0, "max_junction_c": 125.0, "note": "0-45 °C 为允许充电温度窗口，来自 protection_config.yaml"}`
- 测试限制：`{"input_test_v": 18.0, "charge_current_test_a": 1.0, "ambient_temperature_c": 25.0}`

备注：
- OCV 线性模型只用于验证 CC-CV 控制逻辑，不能替代真实电芯特性。
- V3 Charger 仍有 1 条未连接网络 HIDRV_GATE（U2.21 → Q3.4），原因见 docs/stage2/11 第 4 节；PCB 不可投板。
- V3 PCB 仅为工程设计原型，未投板、未上电、未来料检验。
- 真实硬件验证状态：NOT_VERIFIED。

## DUT：powerlab_buck（PowerLab 12V→5V/2A 非同步 Buck）

- 项目：PowerLab；家族：buck；证据等级：`project_assumption`；硬件验证：否
- 规格来源：`{"evidence_level": "project_assumption", "hardware_verified": false, "spec_files": ["PowerLab/configs/buck_config.yaml", "PowerLab/configs/performance_limits.yaml", "PowerLab/configs/transient_limits.yaml", "PowerLab/docs/Design_Specification.md", "PowerLab/docs/Verification_Report.md"], "verification_refs": ["PowerLab/results/hardware_audit_20261202_111039_37596fdb/audit_report.json", "PowerLab/results/hardware_loop_20261202_104125_b34b4280/loop_summary.json", "PowerLab/results/hardware_loop_20261202_104125_b34b4280/load_step_results.json"]}`
- 输入：`{"min_v": 9.0, "nominal_v": 12.0, "max_v": 16.0}`
- 输出：`{"min_v": 4.75, "nominal_v": 5.0, "max_v": 5.25, "rated_current_a": 2.0, "max_current_a": 2.0}`
- 纹波：`{"max_vpp": 0.05, "limit_source": "PowerLab/docs/Design_Specification.md 第 2 节：输出纹波工程目标 ≤50 mVpp"}`
- 效率：`{"min_percent": 88.0, "measured_percent": 94.8808, "measured_source": "imported_simulation:PowerLab/results/hardware_audit_20261202_111039_37596fdb/audit_report.json", "note": "88% 是 2 A/85 °C 工程目标；94.8808% 是 25 °C 历史仿真复现值，不是硬件实测"}`
- 动态：`{"load_step_max_v": 0.3, "load_step_recovery_max_s": 0.01, "load_step_recovery_tolerance_v": 0.05, "load_step_generic_max_v": 0.6, "line_step_max_v": 0.5, "line_step_recovery_max_s": 0.015, "soft_start_overshoot_max_percent": 10.0, "phase_margin_min_deg": 45.0, "gain_margin_min_db": 6.0, "limit_source": "PowerLab/configs/transient_limits.yaml（不得事后放宽）"}`
- 保护：`{"input_uvlo_v": 4.25, "input_ov_clamp_v": 24.0, "overcurrent_sense_resistor_ohm": 0.025, "overcurrent_threshold_a": null, "output_overvoltage_protection": false, "over_temperature_protection": false, "short_circuit_protection": false, "source": "PowerLab/docs/Design_Specification.md 第 6 节", "notes": ["输出过压保护与过温保护在设计上缺失，属 DFMEA 高风险项，不能判 PASS", "过流阈值依赖 TPS40200 手册公式，当前未确认，标 hardware_required"]}`
- 热：`{"operating_min_c": -40.0, "operating_max_c": 85.0, "max_junction_c": 125.0, "simulated_q1_junction_c": 86.3, "simulated_d1_junction_c": 109.0, "simulated_source": "PowerLab/docs/Verification_Report.md 第 3.2 节（一维热模型）"}`
- 测试限制：`{"vin_test_min_v": 9.0, "vin_test_max_v": 16.0, "load_test_max_a": 2.0, "ambient_temperature_c": 25.0}`

备注：
- 全部数值来自 PowerLab 既有工程规格与可复现仿真产物，本文件不新造指标。
- 负载阶跃历史失败（100 µF，0.5493 V）必须保留为问题单，不得通过放宽限值消除。
- 真实硬件验证状态：NOT_VERIFIED。
