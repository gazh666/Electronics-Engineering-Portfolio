# 简历项目描述（电源硬件研发方向）

> 三个独立项目，不合并。所有数字来自仓库脚本实际运行；类型与设计版本已标注。
> 共同边界：0 项真实硬件实测；不得表述为量产/硬件验证/车规认证。

---

## 项目一：PowerLab — 12 V→5 V/2 A 100 kHz 非同步 Buck 设计与仿真验证

**技术栈**：PySpice/ngspice、平均模型、开关级模型、环路 Bode、损耗/热计算、容差扫描

- 建立 12 V→5 V/2 A、100 kHz 非同步 Buck（高侧 P-MOS + 肖特基续流）的开关级与平均模型，复现功率级效率 **94.8808%**、输出纹波 **10.122 mVpp**、软启动过冲 **0.457982%**（设计版本 `combo_C`：68 µH / 330 µF / ESR 5 mΩ，25 °C）。
  - 证据：`PowerLab/docs/evidence/hardware_audit_20261202_163313_396f00af/audit_report.json`；性质：SPICE 仿真（非实测）。
- 在固定 0.30 V 验收限值下，把 1→2 A 负载偏差从 **0.5493 V（100 µF）** 改善到 **0.2031 V（660 µF，−63%）**，相位裕度 **59.99°**；完成容差/温度扫描，最坏 PM **51.10°**。
  - 证据：`PowerLab/docs/evidence/hardware_loop_20261202_155634_cc48637c/`；注意：100/330/660 µF 属不同版本，不可拼接。
- 建立 22 位号 BOM、11 项降额（11/11 PASS）、7 类损耗分解与一维电热迭代；85 °C/2 A 下总损耗 **860.2 mW**、Q1/D1 结温 **86.3/109.0 °C**、效率 **92.08%**（解析重算，**不可**与 25 °C SPICE 的 94.88% 对比）。
  - 证据：`PowerLab/hardware/BOM.xlsx`、`PowerLab/docs/Thermal_Analysis.md`。
- 定位并如实保留 2 条真实超限：12→9 V **0.5575 V**、12→16 V **0.5427 V**（330 µF，限 0.50 V）。完成 330/660/820/1000 µF 扫描：仅 **1000 µF** 在仿真中通过（0.4963/0.4826 V），作为待评审候选，未进 BOM。
  - 证据：`PowerLab/docs/Dynamic_Optimization_Report.md`、`final_acceptance/Design_Version_and_Condition_Matrix.xlsx`。
- 增益裕度保持 **NOT_RESOLVED**：1 Hz–1 MHz 相位最低 −161.5°，无 −180° 交越，GM 无定义；未虚构 6 dB 或无穷大。
  - 证据：`PowerLab/docs/Loop_Stability_Report.md`、`bode.csv`。

---

## 项目二：BatteryLab — BQ76922 BMS + BQ24610 充电器（四层 PCB）

**技术栈**：BQ76922/BQ24610、KiCad 10、四层 PCB、ERC/DRC、BOM/替代料、降额、DFMEA、误差预算

- 对 BQ76922（33 项）与 BQ24610（25 项）共 **58 项引脚**逐项核对，0 不一致；完成两套四层 PCB 的 V3 布局布线：BMS **361 走线 / 63 过孔 / 0 unconnected**，Charger **376 / 58 / 1 unconnected（HIDRV_GATE）**；ERC 均 0 error，DRC 均 0 error。
  - 证据：`BatteryLab/docs/stage2/kicad_api_regression.json`、`BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md`；性质：EDA 检查，非上电验证。
- 修复 KiCad 10 `PCB_VIA.GetWidth` 断言：建立 `eda_tools/kicad_compat.py`（先判 VIA，再 ARC/TRACK；`GetWidth(layer)`；`GetDrillValue()`），接入 4 个审计模块，真实 PCB 保存/重载对象数一致、无 wxWidgets 弹窗。
  - 证据：`BatteryLab/eda_tools/kicad_compat.py`、`BatteryLab/scripts/kicad_api_regression.py`。
- 关闭 Shunt 精度缺陷：RS1 改为 Vishay **WSK2512R0100FEA**（10 mΩ、±1%、TCR **±35 ppm/°C**、1 W、四端），电流误差预算由 36.666 mA 重算为 **WCCA 31.979 mA / RSS 25.195 mA**。
  - 证据：`BatteryLab/hardware/BOM_BatteryLab_Stage2.xlsx`、`BatteryLab/hardware/Derating_Analysis.csv`、`BatteryLab/stage2/accuracy.py`；边界：Datasheet 值，未做来料检验。
- 关闭 47 Ω 电阻降额 FAIL：R101–R105 改为 Yageo **RC2512FK-0747RL**（47 Ω ±1% 1 W 2512），最坏功耗 **200.6 mW = 20.1% of 1 W**（原 1206 为 80.2% FAIL）。
  - 证据：`BatteryLab/hardware/Derating_Analysis.csv`。
- 建立 59 行 BOM、15 项替代料、17 项 DFMEA 与 11 项故障注入；识别并保留 Charger **HIDRV_GATE OPEN**（唯一 0.811 mm 走廊 + 0.6/0.3 过孔无合法落点），给出重扇出方案，未用删网/放宽间距掩盖。
  - 证据：`BatteryLab/docs/stage2/11...md` §4、`final_acceptance/Defect_Closure_Matrix.xlsx`。

---

## 项目三：TestLab — 单板测试自动化与需求追溯平台

**技术栈**：Pytest、PyVISA-sim、DUT 规格、需求追溯、DFMEA 映射、安全限值

- 建立 3 DUT、40 需求、55 用例（20 参数化）的统一验证平台，打通 Requirement→Case→Execution→Result→Issue；实跑 **94 条**：**PASS 78 / FAIL 4 / BLOCKED 12**，通过率 **95.12%**。
  - 证据：`TestLab/reports/stage2/stage2_v3_20261202/`；性质：虚拟仪器/软件测试。
- 需求覆盖 **70%**（28/40，可执行需求覆盖 100%）；12 条无硬件需求强制 BLOCKED，**未因 PCB 布线完成而转 PASS**。
  - 证据：`TestLab/docs/Requirement_Traceability.xlsx`。
- 保留 4 条真实 FAIL（PowerLab 100/330 µF 动态项），逐条关联设计版本与修改前后证据；不修改验收限值、不重复造用例。
  - 证据：`TestLab/reports/stage2/stage2_v3_20261202/summary.json`。
- 完成 DUT 规格与 BatteryLab V3 / PowerLab 最新运行的同步，避免引用已失效的 V2 PCB 或旧 Shunt 参数。
  - 证据：`TestLab/configs/duts/*.yaml`。

---

## A4 单页版（压缩）

**电源硬件研发（个人工程原型）**｜Python/PySpice/ngspice、KiCad 10、PyVISA-sim、BQ76922/BQ24610

- **PowerLab**：12 V→5 V/2 A/100 kHz 非同步 Buck 建模；效率 94.88%、纹波 10.12 mVpp、软启动过冲 0.458%（25 °C SPICE）；负载偏差 0.549→0.203 V（660 µF），PM 59.99°；同步/非同步仅行为级对比（+3.53 pp，开关级 BLOCKED）；如实保留输入阶跃 0.5575/0.5427 V FAIL 与 GM 无定义结论。
- **BatteryLab**：BQ76922/BQ24610 共 58 引脚 0 错；两套四层 PCB V3 布线（BMS 0 unconnected，Charger 1 条 OPEN）；KiCad 10 API 兼容层；Shunt 换 WSK2512（±35 ppm/°C），误差 31.98 mA WCCA；47 Ω 改 2512 1 W，降额 20.1%。
- **TestLab**：40 需求/55 用例/94 执行，PASS 78、FAIL 4、BLOCKED 12，通过率 95.12%、覆盖 70%；硬件项全部保留 BLOCKED。
- **边界**：0 项硬件实测；EDA/仿真/软件测试结论，不表述为量产或车规经验。

## 使用说明

- 面试中先说明“全部为仿真/模型/EDA/软件测试”，再讲指标与证据路径。
- 不说“V3 已改板/已可上电”；不说 94.88% 是实测；不声称车规认证。
- 现场验证按 `Live_Demo_Guide.md`（相对路径/环境变量）。
