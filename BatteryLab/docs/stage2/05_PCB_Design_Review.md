# 任务六：原理图与四层 PCB 设计评审报告

> 评审对象：BatteryLab_BMS_V2 与 BatteryLab_Charger_V2。文件为制造候选，未打样、未实测。

## 0. 原理图评审

| 检查项 | 结果 | 说明 |
|---|---|---|
| 58 项芯片引脚 | PASS | BQ76922 33 项 + BQ24610 25 项，0 不一致 |
| 充电电压分压 | CONDITIONAL | 475k/100k 得 12.075 V，目标 12.15 V 差 -0.62% |
| 电芯输入 RC | PASS | 47 Ω + 0.22 µF/节 |
| SRP/SRN 滤波 | FAIL | 仅 100 Ω 串联，无专用差分电容 |
| REG18/REG1 去耦 | FAIL | 2.2 µF 存在，但距 U1 10-15 mm |
| 均衡/滤波电阻降额 | FAIL | 47 Ω 1206 最坏 200.6 mW，80% 额定 |
| 输入 TVS/保险丝 | FAIL | 未装 |
| ALERT/控制引脚 | FAIL | ALERT/CFETOFF/DFETOFF 单端悬空，RST_SHUT 固定 GND |
| 供电完整性 | FAIL | BMS REGIN/BREG 无电源；Charger VCC 单端；两板 12 个 SINGLE_NODE_NET |
| 使能/状态/驱动 | FAIL | Charger CE、ACDRV、BATDRV、STAT1/2、PG 均单端；无输入 FET、无状态灯 |
| 测试点 | PASS | BMS 4 个、充电器 3 个 |

**阻断性发现**：网表显示 BMS U1 的 REGIN(23)/BREG(24) 只互连，没有外部 NPN 预稳压或 BAT 供电；Charger U2 的 VCC(24) 只有芯片单端，CE/ACDRV/BATDRV/STAT1/STAT2/PG 也为单端。ERC 将这些报为 `isolated_pin_label` 警告而非 error，因此“ERC 0 错误”不能作为可工作依据。两板在补全供电、使能、状态与 FET 驱动前，不具备上电条件。

> 后续修复：`BatteryLab_BMS_V3` / `BatteryLab_Charger_V3` 原理图已补齐上述网络，
> ERC `isolated_pin_label` 由 12 条降为 0（剩余 `endpoint_off_grid` 与符号库提示）。
> **V3 PCB 尚未布局布线，本节评审结论仍适用于 V2 制造候选板。**
> 详见 `docs/stage2/10_Blocking_Defect_Repair_Record.md`。

## 1. 板级几何

| 板卡 | 层数 | 尺寸 mm | 器件数 | 走线段 | 过孔 | 走线总长 mm | 测试点 |
|---|---|---|---|---|---|---|---|
| BMS | 4 | 100.1×72.1 | 34 | 304 | 46 | 1236.118 | TP1, TP2, TP3, TP4 |
| CHARGER | 4 | 100.1×72.1 | 33 | 316 | 50 | 1207.119 | TP5, TP6, TP7 |

## 2. 关键网络

### BMS

| 网络 | 长度 mm | 最小线宽 mm | 最大线宽 mm | <0.5 mm 段数 | 过孔 | DC 电阻 Ω |
|---|---|---|---|---|---|---|
| BAT_POS | 64.03 | 0.18 | 1.00 | 35 | 0 | 0.1456 |
| PACK | 0.00 | — | — | 0 | 0 | — |
| GND | 363.69 | 0.18 | 0.18 | 63 | 25 | 1.0149 |
| SENSE_P | 41.41 | 0.18 | 0.18 | 9 | 2 | 0.1162 |
| SENSE_N | 55.14 | 0.15 | 0.25 | 8 | 2 | 0.1463 |
| BAT_AFE | 10.47 | 0.18 | 0.18 | 3 | 0 | 0.0292 |
| CELL_0_POS | 40.65 | 0.18 | 0.18 | 9 | 0 | 0.1134 |
| CELL_1_POS | 24.45 | 0.18 | 0.18 | 8 | 0 | 0.0682 |
| CELL_2_POS | 27.85 | 0.18 | 0.18 | 8 | 2 | 0.0783 |

> DC 电阻为该网络上所有走线段串联估算，含细采样分支，不等于主功率路径电阻；GND 未计入 In1 平面。

- In1.Cu 非 GND 走线：CELL_2_NEG=15.609 mm, CELL_2_POS=16.54 mm, CHG_GATE=14.522 mm, DSG_GATE=18.878 mm, NTC_INPUT=38.453 mm, PACK_NEG=30.159 mm, REG1_3V3=16.756 mm, SENSE_N=26.984 mm, SENSE_P=14.395 mm
- In1.Cu 非 GND 总长：192.3 mm（地平面被开槽）

### CHARGER

| 网络 | 长度 mm | 最小线宽 mm | 最大线宽 mm | <0.5 mm 段数 | 过孔 | DC 电阻 Ω |
|---|---|---|---|---|---|---|
| ADAPTER_P | 100.62 | 0.18 | 1.00 | 45 | 3 | 0.2533 |
| ADAPTER_N | 39.45 | 0.18 | 0.18 | 4 | 1 | 0.1113 |
| PHASE | 108.53 | 0.18 | 1.00 | 42 | 2 | 0.2505 |
| SENSE_P | 97.26 | 0.18 | 1.50 | 14 | 2 | 0.2607 |
| SENSE_N | 84.32 | 0.18 | 1.50 | 9 | 2 | 0.1802 |
| GND | 425.38 | 0.18 | 0.18 | 72 | 28 | 1.1870 |
| VCC | 0.00 | — | — | 0 | 0 | — |
| VFB | 22.29 | 0.18 | 0.18 | 14 | 2 | 0.0628 |

> DC 电阻为该网络上所有走线段串联估算，含细采样分支，不等于主功率路径电阻；GND 未计入 In1 平面。

- In1.Cu 非 GND 走线：ADAPTER_N=38.819 mm, HIDRV_GATE=26.34 mm, ISET2=17.459 mm, LODRV_GATE=25.312 mm, SENSE_N=44.704 mm, SENSE_P=27.322 mm, VFB=12.186 mm
- In1.Cu 非 GND 总长：192.1 mm（地平面被开槽）

## 3. 去耦与采样布局

- BMS：最远去耦/滤波件 R105=27.659 mm, R104=24.187 mm, R101=21.84 mm, R103=21.84 mm, R102=21.0 mm, C103=17.692 mm
- CHARGER：最远去耦/滤波件 C206=39.446 mm, C207=37.947 mm, C205=34.409 mm, C203=30.0 mm, C202=24.0 mm, C204=18.974 mm

REG18/REG1 去耦距离 10-17 mm，远超“紧邻引脚”的常规要求，列为 HIGH。

## 4. ERC / DRC 实跑结果

### BMS

- ERC：错误 0，警告 59，总计 59。类型分布：{'endpoint_off_grid': 51, 'isolated_pin_label': 5, 'lib_symbol_issues': 3}
- DRC：错误 0，警告 1，未连接 0。类型分布：{'lib_footprint_mismatch': 1}
- 原理图一致性：4 项（安装孔/测试点等非电气件差异，逐条保留）。

### CHARGER

- ERC：错误 0，警告 50，总计 50。类型分布：{'endpoint_off_grid': 40, 'isolated_pin_label': 7, 'lib_symbol_issues': 3}
- DRC：错误 0，警告 1，未连接 0。类型分布：{'lib_footprint_mismatch': 1}
- 原理图一致性：4 项（安装孔/测试点等非电气件差异，逐条保留）。

告警未被隐藏：ERC 59/50 条、DRC 1/1 条全部保留在 `results/stage2/eda/*.json`。

## 5. 评审检查表

| 检查项 | BMS | 充电器 | 说明 |
|---|---|---|---|
| 大电流路径宽度 | CONDITIONAL | CONDITIONAL | 2.5 A/10 °C 需 1.063 mm，实际主功率 1.0 mm；4 A 需 2.033 mm |
| 过孔载流 | PASS | PASS | GND 25 孔/信号 2 孔束，一阶电阻 <1 mΩ |
| Shunt Kelvin | FAIL | FAIL | SENSE_P/N 长度 41.4/55.1 mm，差 13.7 mm，且跨 In1 开槽 |
| 模拟/功率隔离 | FAIL | CONDITIONAL | In1 地平面混入 CELL/栅极/NTC 走线 |
| 栅极走线 | CONDITIONAL | CONDITIONAL | 100 Ω 栅极电阻存在；回路面积未量化 |
| 开关节点面积 | N/A | CONDITIONAL | PHASE 网络长度与铜面积需实测 EMI |
| 地平面完整性 | FAIL | FAIL | In1 非 GND 走线分别 192 mm/161 mm |
| 去耦位置 | FAIL | CONDITIONAL | U1 去耦 10-17 mm；U2 需复核 |
| 采样线保护 | CONDITIONAL | PASS | BMS：47 Ω + 0.22 µF 用于电芯输入；SRP/SRN 仅 100 Ω，缺滤波电容 |
| 测试点 | PASS | PASS | BMS 4 个 TP；充电器需确认关键节点 |
| 散热铜皮 | CONDITIONAL | CONDITIONAL | 未见专门热焊盘铺铜面积报告 |
| DFM/DFA | CONDITIONAL | CONDITIONAL | 未做板厂 DFM，封装间距仅 DRC 规则检查 |

## 6. 修改建议（未执行改版）

1. 将 In1.Cu 的非 GND 走线迁到 In2.Cu 或 B.Cu，保证 GND 参考平面连续。
2. SENSE_P/SENSE_N 改为等长、并行、从 Shunt 焊盘内侧直接引出的 Kelvin 对，避开功率路径。
3. C104/C105 移到 U1 REG18/REG1 引脚 5 mm 内；C202-C207 同理靠近 U2。
4. 主功率路径 2.5 A 段加宽到 ≥1.1 mm，或改用 2 oz 铜/开窗加锡。
5. 增加输入 TVS、保险丝与 ESD 器件位置。

## 6.1 修改前后预期对比（分析值，未改版未实测）

| 项目 | 修改前 | 修改后（预期） | 依据 |
|---|---|---|---|
| In1.Cu 非 GND 走线 | 192.3 mm (BMS) / 192.1 mm (充电器) | 0 mm | 完整参考平面 |
| SENSE_P/N 长度差 | 13.7 mm (BMS) | <1 mm | 等长 Kelvin |
| U1 去耦距离 | 10-17 mm | <5 mm | 紧邻引脚 |
| 主功率 2.5 A 线宽 | 1.0 mm | ≥1.1 mm | IPC-2221 10 °C 温升 |
| 47 Ω 功耗余量 | 80.2% of 0.25 W | <50% | 改 1 W |
| SRP/SRN 滤波 | 无电容 | 0.1 µF 差分 | Datasheet RC 建议 |

## 7. 制造候选状态

- 已在 `hardware/fab/BMS_V2/` 与 `hardware/fab/Charger_V2/` 整理 V2 Gerber、钻孔、BOM、坐标与原理图，并打包为 zip。
- 原 `release/gerbers/` 同时存在历史 `*_V1-*` 文件，已确认 V2 文件时间戳为 2026-11-27 17:13；制造包只复制 `*_V2-*`，避免误发 V1。
- Gerber、BOM、坐标文件齐套，但未做板厂 DFM、未打样、未装配。
- 不得宣称“已制造验证”或“可直接量产”。
