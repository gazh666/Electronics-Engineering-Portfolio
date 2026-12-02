# 任务二：原厂 Datasheet 深度核查与设计偏差

## 1. 核查来源

| 器件 | 本地 Datasheet | 核查页码 |
|---|---|---|
| BQ76922 | `references/datasheets/bq76922_datasheet.pdf` (SLUSE86A) | p.1, p.3-4, p.29, p.62 |
| BQ24610 | `references/datasheets/bq24610_datasheet.pdf` (SLUS892D) | p.1, p.4, p.17-18 |
| CSD18540Q5B | `references/datasheets/csd18540q5b.pdf` (SLPS488B) | p.1-3 |
| CSD17578Q5A | `references/datasheets/csd17578q5a.pdf` (SLPS526) | p.1-3 |
| CSD17581Q5A | `references/datasheets/csd17581q5a.pdf` (SLPS630) | p.1-3 |
| WSL2010 | `references/datasheets/wsl.pdf` (Doc 30100) | p.1-2 |
| SRN6045 | `references/datasheets/srn6045.pdf` | p.1 |

## 2. 关键参数与设计映射

| 芯片/器件 | Datasheet 关键参数 | 本设计取值 | 一致性 |
|---|---|---|---|
| BQ76922 | 3S-5S、16-bit VADC/CADC、I2C、被动均衡、高边 NFET 驱动 | 3S，VC1/VC2/VC5，I2C 400 kHz，内部均衡 | PASS |
| BQ76922 SRP/SRN | 建议 100 Ω 串联 + RC，Kelvin 从焊盘内侧 | 100 Ω 串联；无专用 SRP/SRN 滤波电容（C104/C105 为 REG18/REG1 的 2.2 µF） | FAIL（缺滤波电容） |
| BQ76922 分流 TC | ≤50 ppm/°C | WSL2010 10 mΩ 档 ±110 ppm/°C | FAIL（已知偏离） |
| BQ24610 | 5-28 V 输入、1-6S、600 kHz、VFB 2.1 V±0.5% | 18 V、3S、600 kHz、2.1 V | PASS |
| BQ24610 充电电压 | V_BAT=2.1×(1+R2/R1) | 475 k/100 k → 12.075 V（目标 12.15 V） | 偏差 -0.62% |
| CSD18540Q5B | 60 V, 2.2 mΩ max@10V, Qg 41 nC typ, RθJA 50 °C/W | Q1/Q2 背靠背 | PASS |
| CSD17578Q5A | 30 V, 6.9 mΩ max@10V, Qg 17.2 nC typ | Q3 高边 | PASS |
| CSD17581Q5A | 30 V, 3.4 mΩ max@10V, Qg 41 nC typ | Q4 低边 | PASS |
| SRN6045-220M | 22 µH, DCR 0.142 Ω, Isat 1.9 A, Irms 1.5 A | L1 | PASS（峰值 60.5%） |

## 3. 原厂参考设计对比

| 项目 | 原厂建议/参考 | 本设计 | 结论 |
|---|---|---|---|
| 电芯输入 RC | 20-100 Ω + 0.1-1 µF，靠近引脚 | 47 Ω + 0.22 µF | 参数在区间内；布局距离 13-28 mm，偏离 |
| 未用 VC 通道 | 短接到相邻 VC 或经电阻/电容 | VC3A/3B 短到 VC2；VC4A/4B 接 cell3 负 | 连接满足；需确认寄存器通道配置 |
| SRP/SRN | 100 Ω 从 Shunt 焊盘内侧独立引出，并加 RC | 100 Ω，无专用滤波电容；SENSE_P/N 长度 41.4/55.1 mm | 电气连接满足；缺电容 + 长度差 13.7 mm + 跨平面开槽，布局偏离 |
| 栅极驱动 | 100 Ω 栅极电阻，20 nF 负载 | 100 Ω（R 网络） | PASS |
| 去耦 | REG18/REG1 紧邻引脚 | C104/C105 距 U1 10-15 mm | FAIL（布局） |
| 充电电压 | VFB 2.1 V，1% 分压 | 475 k/100 k 1% | 功能满足；目标 12.15 V 实际 12.075 V |

## 4. 设计偏差与修复记录

| ID | 偏差 | 影响 | 本阶段处理 | 状态 |
|---|---|---|---|---|
| DEV-01 | WSL2010 10 mΩ TCR 记成 75 ppm/°C | 低估电流温漂 | 按 Datasheet 30100 更正为 ±110 ppm/°C，更新 design_review 与设计文档 | 已修复文档/计算口径 |
| DEV-02 | WSL2010R0100FEA 为 F 档 ±1.0%，而候选 D 预算按 0.05% Shunt 计算 | 6.666 mA 不可由当前 BOM 实现 | 新增 ±1.0% 与 0.5% 两档更正预算；BOM 替代料给出 D 档 ±0.5% 方案 | 已量化，待选型确认 |
| DEV-03 | 47 Ω 1206 均衡/滤波功耗 200.6 mW，达 80% 额定 | 长期可靠性风险 | 判定降额 FAIL；建议改 2512 1 W 或两并 | 未改板，待硬件验证 |
| DEV-04 | In1.Cu 地平面被 192 mm 信号走线开槽 | 回流路径不完整、EMI 风险 | PCB 评审列为 HIGH，建议改走 In2/B.Cu | 未改版 |
| DEV-05 | REG18/REG1 去耦距芯片 10-17 mm | 去耦失效、噪声升高 | 评审列为 HIGH，建议 <5 mm | 未改版 |
| DEV-06 | 12.15 V 目标与实际 12.075 V 差 -0.62% | 充电截止偏低 | 记录为设计偏差；精确 12.15 V 需 R2/R1=4.7857，E96 无精确组合，需 0.1% 电阻或改目标 | 待确认目标 |
| DEV-07 | 未装输入 TVS/ESD 与保险丝 | 浪涌/ESD 风险 | BOM 替代料新增 SMBJ18A 建议 | 未验证 |
| DEV-08 | SRP/SRN 只有 100 Ω 串联，无专用滤波电容 | 电流采样噪声/抗扰下降 | Datasheet 要求 RC；建议增加 0.1 µF 差分电容（0603） | 未改板 |
| DEV-09 | battery_system.yaml 电芯容量基准写 3.0 Ah，数据集为 2.0 Ah | SOC/能量口径不一致 | 已更正为 2.0 Ah，并加入审计发现 | 已修复配置 |
| DEV-10 | ALERT/CFETOFF/DFETOFF 为芯片单端网络，RST_SHUT 固定 GND | 无法外部监控/复位/强制关断 | 引脚矩阵新增 SINGLE_NODE_NET 检查；建议引出 ALERT 与 RST | 未改板 |

## 5. 结论

- 58 项引脚连接全部正确；BQ76922/BQ24610 的核心公式与基准电压使用正确。
- 真实问题集中在器件档位（Shunt TCR/容差）、无源件降额、四层板平面完整性与去耦布局，而不是引脚接错。
- 所有“修复”仅限文档/计算/BOM 口径；未改原理图与 PCB，未做硬件验证。

## 6. 阻断级缺陷修复方案（未实施）

| 缺陷 | 建议电路 | 新增器件 | 影响 |
|---|---|---|---|
| BMS REGIN/BREG 无供电 | 外部 NPN 预稳压：BREG→基极，BAT→集电极（经 1 kΩ），REGIN→发射极；REGIN 加 1 µF/10 V | MMBT3904（SOT-23）、1 kΩ、1 µF | 改原理图 + PCB，需重新布局 |
| BMS LD/PACK 检测悬空 | PACK→分压（如 1 MΩ/100 kΩ）→PACK 引脚；LD 按 Datasheet 接 PACK 或分压 | 2 电阻 + 1 电容 | 改原理图 + PCB |
| BMS ALERT/CFETOFF/DFETOFF 悬空 | ALERT 上拉 100 kΩ 到 REG1 并引到 J3；CFETOFF/DFETOFF 按需接 MCU 或固定电平 | 100 kΩ、连接器引脚 | 改原理图 + PCB |
| Charger VCC 无供电 | ADAPTER_P→10 Ω→VCC，VCC 加 1 µF/25 V；按 Datasheet 加 RC | 10 Ω、1 µF | 改原理图 + PCB |
| Charger CE 悬空 | ADAPTER_P 经 100 kΩ/100 kΩ 分压到 CE，确保上电使能 | 2×100 kΩ | 改原理图 + PCB |
| Charger ACDRV/BATDRV 未用 | 增加输入/电池 PFET 及栅极网络，或明确不使用并在原理图标注 DNP | 2×PFET、栅极电阻/电容 | 改原理图 + PCB |
| STAT1/STAT2/PG 未接 | 各经 1 kΩ 接 LED 到 REGN，或引到测试点 | 3×LED、3×1 kΩ | 改原理图 + PCB |

> 以上方案未实施：当前阶段没有改板授权/硬件条件，且新增器件会改变 PCB。不得把“已给出方案”写成“已修复”。
