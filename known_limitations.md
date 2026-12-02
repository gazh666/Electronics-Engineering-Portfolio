# 已知工程局限 (Known Limitations)

本文件如实记录 BatteryLab 两块四层 PCB 及整个作品集的工程局限。
**不得为了美化作品集而删除或淡化以下内容。**
三项目统一版见 [docs/final_acceptance/Known_Limitations.md](docs/final_acceptance/Known_Limitations.md)。

> 明确禁止的表述：**Production Ready、Hardware Validated**。
> 本项目是个人工程研究原型，未经过任何正式投产或硬件验证。

## 0. 阻断级缺陷：V2 存在 12 个 SINGLE_NODE_NET

- BMS V2：5 个（REGIN/BREG 无外部供电；LD/PACK、ALERT、CFETOFF/DFETOFF 单端）。
- Charger V2：7 个（VCC、CE、ACDRV、BATDRV、STAT1、STAT2、PG 单端）。
- ERC 将这些报为 `isolated_pin_label` 警告而不是 error，因此 **ERC 0 错误不等于可上电**。
- 已生成 V3 原理图补齐 18 个供电/检测/使能/状态器件，`isolated_pin_label` 12→0；
  **V3 PCB 尚未布局布线，V2 制造候选板仍不可投板/上电**。
- 证据：[BatteryLab/docs/stage2/10_Blocking_Defect_Repair_Record.md](BatteryLab/docs/stage2/10_Blocking_Defect_Repair_Record.md)。

## 1. 布线状态

- 两块 PCB（BMS V2 / Charger V2）**均已完成网络布线**，未连接网络数均为 0。
- 但这只代表拓扑连通性完成，**不代表布局质量已被验证**。

## 2. DRC 仍有警告

- 两块板 DRC 错误均为 **0**。
- 但两块板**各保留 1 项 DRC 警告**（`lib_footprint_mismatch`，封装库版本差异提示）。
- DRC 0 错误 **不等于** 设计无风险；最高频、最小间距、电流密度等仍需工艺复核。

## 3. ERC 仍有 109 项警告

- 原理图 ERC 错误为 0。
- 但仍存在 **109 项警告**：BMS 59 项、充电器 50 项（`endpoint_off_grid`、`isolated_pin_label`、
  `lib_symbol_issues`）。
- 这些警告已在 `BatteryLab/hardware/eda/review/schematic_warning_review.csv` 中逐条分类。
- **V3 原理图已把其中 12 条 `isolated_pin_label` 降为 0**，但 `endpoint_off_grid` 与
  符号库提示仍保留；V2 的 109 条警告作为缺陷证据保留，不删除。
- **分类归档不等于问题全部消除**，部分警告反映符号/连线规范问题仍未彻底解决。

## 4. 安装孔导致的一致性差异

- 两块板各有 **4 项原理图—PCB 一致性差异**（`schematic_parity`）。
- 差异全部来自 4 个仅 PCB 侧存在的安装孔（H1–H4），无电气连接，属预期差异。
- 已记录，但不代表双方向完全一致。

## 5. 高频布局未验证

- 充电器 **SW 开关节点铜走线长度为 108.5 mm**（`PHASE` 网络），对 Buck 开关回路而言偏长。
- 开关节点的高频布局、环路面积、寄生电感与 EMI 辐射 **均未验证**（NOT_VERIFIED）。

## 6. 参考平面连续性待评估

- In1 参考平面被部分走线穿越（BMS 48 段 / 充电器 35 段位于 In1.Cu）。
- In1 参考平面连续性 **存在待评估问题**，信号完整性与回流路径未分析。

## 7. 未进行的硬件测试

以下项目**全部未执行**（NOT_VERIFIED）：

- 实际热测试（温升、结温、热阻）。
- EMI / EMC 测试。
- 信号完整性（SI）与电源完整性（PI）仿真/实测。
- 硬件功能测试（上电、充电、保护动作、均衡动作）。
- 实际制板、焊接。
- 真实电池上电、充放电与保护触发实验。

## 8. 定位

- 本设计属于**个人工程研究原型**，可用于展示设计流程与工具能力。
- **不具备正式投产验证**，不得作为实际电池管理板卡或充电器的接线、制造依据。
- 所有电气与性能数值均来自仿真、解析计算、公开数据或 EDA 检查，**不是商业 BMS 板卡实测值**。
