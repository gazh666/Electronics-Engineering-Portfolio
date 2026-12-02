# 阻断级缺陷分析与修复记录：12 个 SINGLE_NODE_NET

> 修复对象：`BatteryLab_BMS_V2` / `BatteryLab_Charger_V2` 原理图。
> 修复结果：`BatteryLab_BMS_V3` / `BatteryLab_Charger_V3` 原理图，ERC `isolated_pin_label` 由 12 条降为 0。
> **PCB 状态：V2 未改动，V3 PCB 尚未布局布线，因此两块 V2 板仍不具备上电条件。**
> 本记录不构成硬件实测或制造验证。

## 1. 缺陷复现

| 板卡 | SINGLE_NODE_NET | ERC isolated_pin_label | 说明 |
|---|---:|---:|---|
| BMS V2 | 5 | 5 | REGIN/BREG 无外部供电路径；LD/PACK 单端；ALERT/CFETOFF/DFETOFF 单端 |
| Charger V2 | 7 | 7 | VCC 单端；CE/ACDRV/BATDRV/STAT1/STAT2/PG 单端 |
| 合计 | 12 | 12 | ERC 0 error 不代表可工作 |

复现命令：

```powershell
& "$env:KICAD_PYTHON" -B -m scripts.verify_final_pcb BatteryLab_BMS_V2
& "$env:KICAD_PYTHON" -B -m scripts.verify_final_pcb BatteryLab_Charger_V2
```

## 2. 修复电路（V3 原理图）

生成命令：

```powershell
conda run -n kaifa_battery python -B -m scripts.build_eda_schematic --version=V3 --with-support
```

### 2.1 BMS（8 个新增器件）

| 位号 | 值 | 连接 | 作用与依据 | 待确认 |
|---|---|---|---|---|
| R115 | 0 Ω | BAT_POS → REGIN | 3S 最高 12.75 V，为 REG1 LDO 提供输入；BREG 已在网表中连 REGIN | REGIN 绝对最大电压需按 SLUSE86A 复核 |
| C106 | 1 µF | REGIN → GND | REGIN 去耦 | 封装/耐压按 25 V 选取 |
| R116 | 1 MΩ | PACK_POS → LD_SENSE | LD 负载检测串联电阻（文档 80 第 9 节） | 阈值分压比需实测 |
| R117 | 1 MΩ | PACK_POS → PACK_SENSE | PACK 组端检测串联电阻 | 与 C107 组成 1 MΩ/0.1 µF |
| C107 | 0.1 µF | PACK_SENSE → GND | PACK 检测滤波 | — |
| R118 | 10 kΩ | REG1_3V3 → ALERT | ALERT 开漏上拉（文档 80 第 8 节） | MCU 侧是否引出需系统定义 |
| R119 | 100 kΩ | CFETOFF_CTRL → GND | 默认不禁止充电 FET | 上电默认电平需按数据手册确认 |
| R120 | 100 kΩ | DFETOFF_CTRL → GND | 默认不禁止放电 FET | 同上 |

### 2.2 Charger（10 个新增器件）

| 位号 | 值 | 连接 | 作用与依据 | 待确认 |
|---|---|---|---|---|
| R211 | 10 Ω | INPUT_RAW → VCC | VCC 从适配器取电的限流/滤波电阻 | VCC 5–28 V，18 V 适配器在范围内 |
| C208 | 1 µF | VCC → GND | VCC 去耦 | — |
| R212 | 10 kΩ | CHARGE_ENABLE → GND | 默认使能充电（按 CE 低有效假设） | **CE 极性必须按 SLUS892D 复核** |
| R213 | 1 kΩ | REGN → LED_STAT1_A | STAT1 指示灯限流 | LED 正向电流按 REGN 电压核算 |
| D3 | LED | LED_STAT1_A(A) → STAT1_LED(K) | 充电状态指示（开漏灌电流） | 颜色/亮度未定 |
| R214 | 1 kΩ | REGN → LED_STAT2_A | STAT2 指示灯限流 | — |
| D4 | LED | LED_STAT2_A(A) → STAT2_LED(K) | 充电完成指示 | — |
| R215 | 1 kΩ | REGN → LED_PG_A | PG 指示灯限流 | — |
| D5 | LED | LED_PG_A(A) → PG_LED(K) | 电源正常指示 | — |
| R216 | 100 kΩ | ACDRV_GATE → GND | 未装输入 PFET 时栅极默认关断 | 若装 ACFET 必须删除并改驱动网络 |
| R217 | 100 kΩ | BATDRV_GATE → GND | 未装电池 PFET 时栅极默认关断 | 同上 |

> ACDRV/BATDRV 的 100 kΩ 下拉只用于“无 FET”配置，不能替代数据手册要求的
> ACFET/BATDRV PFET 及栅极网络；若后续加装 PFET，必须重新设计。

新增器件的建议型号与认定状态见 `hardware/BOM_V3_Repair_Additions.csv`
（Yageo 0603、Samsung X7R、Kingbright 0603 LED），全部只到
`DATASHEET_VERIFIED`，尚未来料检验与上板验证。

## 3. 修复后实测（KiCad 10 ERC）

| 板卡 | 修复前 ERC 总数 | 修复后 ERC 总数 | isolated_pin_label | SINGLE_NODE_NET | 58 项引脚审计 |
|---|---:|---:|---:|---:|---|
| BMS V3 | 59 | 54 | **0** | 0（仅 3 个允许悬空：PCHG/PDSG/TS2） | 33/33，0 不一致 |
| Charger V3 | 50 | 43 | **0** | 0 | 25/25，0 不一致 |

剩余告警为 `endpoint_off_grid`（51/40）与 `lib_symbol_issues`（3/3），属于绘图网格与
符号库提示，不是网络缺失；未通过隐藏或降级规则消除。

## 4. V3 PCB 状态（2026-12-02 更新）

- V3 两块 PCB 已按 V3 原理图重新布局、布线与 DRC 检查：
  - **BMS V3**：ERC 0 error，DRC 0 error，unconnected 0；361 段走线、63 个过孔。
  - **Charger V3**：ERC 0 error，DRC 0 error，unconnected 1（HIDRV_GATE）；376 段走线、58 个过孔。
- 新增 18 个器件封装（BMS 8、Charger 10）已放入 PCB；网络与网表一致。
- 四端分流器 RS1 使用 `R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm`；
  R101–R105 改为 2512 1 W 封装。
- In1.Cu 保持完整 GND 平面，V3 未在 In1 布信号线。
- Charger 的 HIDRV_GATE 仍未布通，**Charger V3 不具备投板条件**；
  BMS V3 已导出 Gerber/钻孔/BOM，但仍为工程样机，未做硬件实测、来料认定、EMI/热验证。
- 详细记录见 `docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md`。

## 5. 对既有结论的影响

- 58 项引脚核查结论不变：V3 中仍为 0 不一致。
- 历史 12 个 SINGLE_NODE_NET 的审计结论对应 V2，保留不改，作为缺陷证据。
- 任务六 PCB 评审的阻断结论仍适用于 V2；V3 修复只解决了原理图网络完整性。
