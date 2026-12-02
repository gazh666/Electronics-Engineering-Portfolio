# Electronics Engineering Portfolio

**Power Electronics · Battery Management · Semiconductor Application · 4-Layer PCB · Engineering Validation**

三个独立、可复现的电子工程原型：**PowerLab**（电源硬件设计与仿真）、
**BatteryLab**（BMS / 充电芯片应用与四层 PCB）、**TestLab**（单板自动化验证平台）。
全部基于真实运行的 ngspice 求解、pytest 回归与 KiCad 10 ERC/DRC 检查，
不伪造数据、不把仿真写成实测、不隐藏失败结论。

> **数据边界**：本仓库是个人工程研究原型。未制板、未焊接、未上电，
> 无真实仪器操作、无真实电池实验；**硬件实测 0 项**。
> 所有性能、温升、精度、保护时间均为仿真 / 解析计算 / 公开数据 / EDA 检查结果。
> 已知局限详见 [known_limitations.md](known_limitations.md)。

---

## 0. 联合验收状态（2026-12-02）

| 项目 | 定位 | 软件测试 | 关键量化结果 | 验收状态 |
|---|---|---:|---|---|
| **PowerLab** | 12 V→5 V / 2 A Buck 电源设计与仿真 | **876 passed** | 效率 94.8808%、纹波 10.122 mVpp、负载阶跃 0.2031 V | 通过（仿真层），输入阶跃仍 FAIL |
| **BatteryLab** | BQ76922 + BQ24610 芯片应用、四层 PCB | **605 passed** | 58 引脚 0 不一致；V3 单端网络 12→0 | 通过（EDA 层），Charger 1 条 OPEN |
| **TestLab** | 3 DUT / 40 需求 / 55 用例的自动化验证 | **568 passed** | 94 条执行：78 PASS / 4 FAIL / 12 BLOCKED | 通过（虚拟仪器层），无真实仪器 |
| **合计** | — | **2049 passed** | 通过率 95.12%，需求覆盖 70%（可执行 100%） | **ACCEPTED WITH LIMITATIONS** |

- 最终验收报告：[Engineering_Final_Audit.md](docs/final_acceptance/Engineering_Final_Audit.md)
- 缺陷关闭矩阵：[Defect_Closure_Matrix.xlsx](docs/final_acceptance/Defect_Closure_Matrix.xlsx)
- 设计版本/工况矩阵：[Design_Version_and_Condition_Matrix.xlsx](docs/final_acceptance/Design_Version_and_Condition_Matrix.xlsx)
- 证据索引：[Project_Evidence_Index.md](docs/final_acceptance/Project_Evidence_Index.md)
- 已知局限：[Known_Limitations.md](docs/final_acceptance/Known_Limitations.md)
- 硬件验证路线：[Hardware_Validation_Roadmap.md](docs/final_acceptance/Hardware_Validation_Roadmap.md)

---

## 1. 三项目研发架构

```
                    ┌──────────────────────────────┐
                    │  需求 / 规格 / Datasheet      │
                    └──────────────┬───────────────┘
                                   │
           ┌───────────────────────┼────────────────────────┐
           ▼                       ▼                        ▼
  ┌─────────────────┐     ┌─────────────────┐      ┌─────────────────┐
  │    PowerLab     │     │   BatteryLab    │      │     TestLab     │
  │ 电源拓扑/器件   │     │  BMS+充电芯片   │      │ 单板自动化验证  │
  │ 损耗/环路/动态  │     │ 四层 PCB / BOM  │      │ 需求→用例→结果  │
  └────────┬────────┘     └────────┬────────┘      └────────┬────────┘
           │ SPICE 结果            │ EDA/误差预算            │ 统一 DUT 规格
           └───────────────────────┴────────────────────────┘
                                   ▼
                    ┌──────────────────────────────┐
                    │ 证据链：JSON / CSV / EDA /   │
                    │ pytest / HTML / 验收文档     │
                    └──────────────────────────────┘
```

| 项目 | 输入 | 输出 | 证据类型 |
|---|---|---|---|
| PowerLab | 拓扑规格、器件 Datasheet | 效率/纹波/环路/热/降额/BOM/DFMEA | SPICE + 解析 + EDA |
| BatteryLab | BQ76922 / BQ24610 Datasheet | 2 套原理图、2 块四层 PCB、BOM、误差预算 | EDA + SPICE + 解析 |
| TestLab | 项目 DUT 规格、需求矩阵 | 执行记录、追溯矩阵、HTML 报告 | 虚拟仪器 + 软件测试 |

---

## 2. PowerLab — 电源硬件设计与仿真

**设计规格**：12 V → 5 V / 2 A 非同步 Buck，68 µH / 330 µF（combo_C），25 °C SPICE；
功率级器件与补偿网络按 BOM 落地（22 位号），并输出 KiCad 原理图/PCB 工程。

| 指标 | 结果 | 限值 / 口径 | 性质 |
|---|---:|---|---|
| 功率级效率 | **94.8808%** | 25 °C、330 µF、68 µH SPICE | SPICE |
| 输出纹波 | **10.122 mVpp** | 同上 | SPICE |
| 软启动过冲 | **0.457982%** | 同上 | SPICE |
| 负载阶跃 1→2 A | **0.2031 V** | ≤0.30 V，660 µF | SPICE **PASS** |
| 相位裕度 | **59.99°**（330 µF 54.25°） | ≥45° | 平均模型 **PASS** |
| 容差/温度最坏 PM | **51.10°** | 13 组扫描 | 平均模型 + 角点 |
| 85 °C 效率 / 结温 | 92.08% / Q1 86.3 °C、D1 109.0 °C | 一维 Rθ 解析 | 解析，未实测 |

**未闭环项（照实保留）**

| 用例 | 330 µF | 660 µF | 限值 | 状态 |
|---|---:|---:|---:|---|
| 输入阶跃 12→9 V | 0.5575 V | 0.5278 V | ≤0.50 V | **FAIL** |
| 输入阶跃 12→16 V | 0.5427 V | 0.5015 V | ≤0.50 V | **FAIL** |
| 增益裕度 | 1 Hz–1 MHz 无 −180° 交越 | — | ≥6 dB | **NOT_RESOLVED**（不虚构） |
| 同步 Buck 开关级 | Timestep too small | — | 收敛 | **BLOCKED** |

1000 µF（输入阶跃 0.4963 / 0.4826 V，PM 67.46°）仅为**仿真研究候选**，未进入 BOM。

**原理图与仿真截图（原生导出）**

![PowerLab Buck 原理图](PowerLab/hardware/kicad/release/powerlab_buck.svg)

![ngspice Buck 开关波形](docs/screenshots/powerlab_buck_switching_waveform.png)

![PowerLab 闭环响应与 Bode](docs/screenshots/powerlab_loop_bode.png)

**证据入口**：[审计原始 JSON](PowerLab/docs/evidence/hardware_audit_20261202_163313_396f00af/audit_report.json) ·
[环路/负载阶跃 JSON](PowerLab/docs/evidence/hardware_loop_20261202_155634_cc48637c/loop_summary.json) ·
[环路报告](PowerLab/docs/Loop_Stability_Report.md) ·
[动态优化报告](PowerLab/docs/Dynamic_Optimization_Report.md) ·
[热分析](PowerLab/docs/Thermal_Analysis.md) ·
[验证报告](PowerLab/docs/Verification_Report.md) ·
[同步 Buck 排查](PowerLab/docs/Synchronous_Buck_Debug_Report.md) ·
[BOM](PowerLab/hardware/BOM.xlsx) ·
[DFMEA](PowerLab/docs/DFMEA.xlsx) ·
[PCB 评审](PowerLab/hardware/PCB_Design_Review.md)

---

## 3. BatteryLab — 芯片应用与四层 PCB

**系统**：3S 锂电池管理（TI BQ76922）+ 18 V→12.075 V / 1 A CC-CV 充电（TI BQ24610）。
两套可编辑 KiCad 原理图 + 两块四层 PCB（100.1 × 72.1 mm），In1.Cu 为完整 GND 平面。

### 3.1 V3 PCB 最终状态

| 板卡 | 走线 | 过孔 | ERC | DRC | 未连接 | 制造状态 |
|---|---:|---:|---|---|---:|---|
| BMS V3 | 361 | 63 | 0 error / 59 warning | 0 error / 1 warning | **0** | 不可投板 |
| Charger V3 | 376 | 58 | 0 error / 43 warning | 0 error / 1 warning | **1（HIDRV_GATE OPEN）** | 不可投板 |

> Charger V3 的 `HIDRV_GATE` 为几何受限：唯一逃逸走廊 0.811 mm，BTST 过孔占用唯一逃逸柱，
> 0.6/0.3 mm 过孔在口袋内无合法落点。冲突坐标、方案与人工调整建议见
> [11 号收尾文档 §4](BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md)。
> **ERC/DRC 0 error 不等于可上电；布局完成不等于样机可用。**

**BMS V3（顶层 / 底层，KiCad 原生 SVG 导出）**

![BMS V3 PCB 顶层](BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/pcb_top.svg)
![BMS V3 PCB 底层](BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/pcb_bottom.svg)

**Charger V3（顶层 / 底层）**

![Charger V3 PCB 顶层](BatteryLab/hardware/eda/BatteryLab_Charger_V3/release/pcb_top.svg)
![Charger V3 PCB 底层](BatteryLab/hardware/eda/BatteryLab_Charger_V3/release/pcb_bottom.svg)

### 3.2 芯片应用与关键选型

| 项目 | 结果 | 依据 |
|---|---|---|
| 芯片引脚核查 | **58 项**（BMS 33 + Charger 25），**0 不一致** | KiCad 网表 vs Datasheet |
| 单端网络 | V2：12 个 → V3 原理图：**0 个** | ERC `isolated_pin_label` |
| 电流采样电阻 | **WSK2512R0100FEA**（10 mΩ ±1% ±35 ppm/°C 1 W 四端） | Vishay Datasheet + 订货编码 |
| 栅极电阻 | **RC2512FK-0747RL**（47 Ω ±1% 1 W 2512） | Yageo Datasheet |
| 电流误差预算 | WCCA **31.979 mA** / RSS **25.195 mA** | 解析 + Monte Carlo |
| 47 Ω 降额 | 最坏 **200.6 mW = 20.1% of 1 W** | 降额核算 **PASS** |
| KiCad 10 API | `PCB_VIA.GetWidth(layer)` 统一兼容层，保存/重载一致 | 回归 JSON |

**证据入口**：[V3 收尾与 API 兼容](BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md) ·
[阻断缺陷修复记录](BatteryLab/docs/stage2/10_Blocking_Defect_Repair_Record.md) ·
[引脚核对矩阵](BatteryLab/docs/stage2/01_Chip_Pin_Verification_Matrix.md) ·
[PCB 设计评审](BatteryLab/docs/stage2/05_PCB_Design_Review.md) ·
[BMS 原理图 PDF](BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/schematic.pdf) ·
[Charger 原理图 PDF](BatteryLab/hardware/eda/BatteryLab_Charger_V3/release/schematic.pdf) ·
[走线指标 JSON](BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/routing_metrics.json)

---

## 4. TestLab — 单板自动化验证平台

基于 PyVISA-sim 的虚拟仪器平台：3 份 DUT 规格、40 条需求、55 个用例（20 个参数化），
链路为 Requirement → Test Case → Execution → Result → Issue。

| 指标 | 结果 |
|---|---|
| 软件测试 | **568 passed** |
| 执行记录 | **94 条：78 PASS / 4 FAIL / 12 BLOCKED** |
| 有效判定通过率 | **95.12%**（78 / 82） |
| 需求覆盖率 | **70.00%**（28 / 40）；可执行需求覆盖 **100%** |
| 4 条 FAIL | PowerLab 动态项 PL-DYN-003/004/008/009（未改限值） |
| 12 条 BLOCKED | 无样机/仪器，**未因 PCB 布线完成而转 PASS** |

**证据入口**：[HTML 测试报告](TestLab/reports/stage2/stage2_v3_20261202/report.html)
（GitHub 不渲染 HTML：点 **Raw** 下载后本地打开；静态截图见
[dashboard](TestLab/assets/screenshots/dashboard.jpg)）·
[summary.json](TestLab/reports/stage2/stage2_v3_20261202/summary.json) ·
[需求追溯矩阵](TestLab/docs/Requirement_Traceability.xlsx) ·
[DFMEA 测试映射](TestLab/docs/DFMEA_Test_Mapping.xlsx) ·
[测量不确定度](TestLab/docs/Measurement_Uncertainty.md) ·
[失败项分析](TestLab/docs/Failure_Analysis_Report.md) ·
[单板测试大纲](TestLab/docs/PCBA_Test_Plan.md)

---

## 5. BOM / 器件选型 / DFMEA / 热分析

| 能力 | 交付物 |
|---|---|
| 工程 BOM 与替代料 | [BatteryLab BOM](BatteryLab/hardware/BOM_BatteryLab_Stage2.xlsx) · [替代料](BatteryLab/hardware/Alternative_Parts.csv) · [PowerLab BOM](PowerLab/hardware/BOM.xlsx) · [替代料](PowerLab/hardware/Alternative_Parts.xlsx) |
| 器件选型依据 | [PowerLab Component Selection](PowerLab/docs/Component_Selection.md) · [BatteryLab 器件认定清单](BatteryLab/hardware/Component_Qualification_Checklist.csv) |
| 降额分析 | [PowerLab Derating](PowerLab/docs/Derating_Analysis.md) · [BatteryLab Derating](BatteryLab/hardware/Derating_Analysis.csv) |
| DFMEA | [PowerLab DFMEA](PowerLab/docs/DFMEA.xlsx) · [BatteryLab DFMEA](BatteryLab/docs/DFMEA.xlsx) · [TestLab 映射](TestLab/docs/DFMEA_Test_Mapping.xlsx) |
| 热分析 | [PowerLab Thermal](PowerLab/docs/Thermal_Analysis.md) · [BatteryLab 降额与热](BatteryLab/docs/stage2/04_Derating_and_Thermal_Report.md) |
| 单板测试大纲 | [BatteryLab 24 项](BatteryLab/docs/stage2/07_Board_Test_Plan.md) · [TestLab PCBA 测试计划](TestLab/docs/PCBA_Test_Plan.md) |

---

## 6. 关键量化成果

| # | 成果 | 数值 | 性质 | 证据 |
|---|---|---|---:|---|
| 1 | Buck 功率级效率 | 94.8808% | SPICE | [Verification](PowerLab/docs/Verification_Report.md) |
| 2 | 输出纹波 | 10.122 mVpp | SPICE | 同上 |
| 3 | 负载阶跃（660 µF） | 0.2031 V / 限 0.30 V | SPICE | [Dynamic](PowerLab/docs/Dynamic_Optimization_Report.md) |
| 4 | 相位裕度（最坏容差） | 59.99° / 51.10° | 平均模型 | [Loop](PowerLab/docs/Loop_Stability_Report.md) |
| 5 | 两板 PCB 未连接项 | BMS 0 / Charger 1（OPEN） | EDA | [routing_metrics.json](BatteryLab/hardware/eda/BatteryLab_BMS_V3/release/routing_metrics.json) |
| 6 | 芯片引脚一致性 | 58 项 0 不一致 | 网表 vs Datasheet | [引脚矩阵](BatteryLab/docs/stage2/01_Chip_Pin_Verification_Matrix.md) |
| 7 | 电流误差预算 | WCCA 31.979 mA / RSS 25.195 mA | 解析 | [精度报告](BatteryLab/docs/stage2/03_Analog_Accuracy_Report.md) |
| 8 | 47 Ω 降额 | 200.6 mW（20.1%） | 解析 | [Derating](BatteryLab/hardware/Derating_Analysis.csv) |
| 9 | 自动化执行通过率 | 95.12%（78/82） | 虚拟仪器 | [report.html](TestLab/reports/stage2/stage2_v3_20261202/report.html) |
| 10 | 三项目软件测试 | 2049 passed | 软件测试 | [Final Audit](docs/final_acceptance/Engineering_Final_Audit.md) |

---

## 7. 面试展示入口（10–15 分钟路径）

1. **Buck 原理图 + 开关波形**：`PowerLab/hardware/kicad/release/powerlab_buck.svg` →
   [ngspice 波形](docs/screenshots/powerlab_buck_switching_waveform.png)。
2. **Bode 与动态响应**：[闭环/Bode 截图](docs/screenshots/powerlab_loop_bode.png) →
   [Loop_Stability_Report](PowerLab/docs/Loop_Stability_Report.md)（说明 GM 为何 NOT_RESOLVED）。
3. **BMS V3 / Charger V3 PCB**：上方 4 张 KiCad 原生 SVG →
   [HIDRV_GATE 冲突几何](BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md) §4。
4. **BOM 与替代料**：[BatteryLab BOM](BatteryLab/hardware/BOM_BatteryLab_Stage2.xlsx) /
   [替代料](BatteryLab/hardware/Alternative_Parts.csv)；展示 Shunt 与 47 Ω 换料依据。
5. **DFMEA 示例**：[PowerLab DFMEA](PowerLab/docs/DFMEA.xlsx) /
   [BatteryLab DFMEA](BatteryLab/docs/DFMEA.xlsx)。
6. **自动化测试报告**：[TestLab report.html](TestLab/reports/stage2/stage2_v3_20261202/report.html) →
   [追溯矩阵](TestLab/docs/Requirement_Traceability.xlsx)。
7. **缺陷修复记录**：[KiCad 10 API 兼容](BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md) ·
   [V2 阻断缺陷](BatteryLab/docs/stage2/10_Blocking_Defect_Repair_Record.md) ·
   [缺陷关闭矩阵](docs/final_acceptance/Defect_Closure_Matrix.xlsx)。

> 演示脚本见 [Live_Demo_Guide.md](docs/final_acceptance/Live_Demo_Guide.md)；
> 简历表述见 [Resume_Achievements.md](docs/final_acceptance/Resume_Achievements.md)；
> 面试问答见 [Interview_Questions.md](docs/final_acceptance/Interview_Questions.md)。

---

## 8. 快速复现

```powershell
# TestLab（虚拟仪器，最快）
conda create -n kaifa python=3.11 pip -y
conda run -n kaifa python -m pip install -r TestLab/requirements.txt -r TestLab/requirements-dev.txt
conda run -n kaifa python -m pytest TestLab/tests -q
Push-Location TestLab; conda run -n kaifa python -m stage2.run_all --run-id demo_readme; Pop-Location

# PowerLab（需要 ngspice DLL）
conda create -n kaifa_power python=3.11 pip -y
conda run -n kaifa_power python -m pip install -r PowerLab/requirements.txt
conda run -n kaifa_power pyspice-post-installation --install-ngspice-dll
conda run -n kaifa_power python -m pytest PowerLab/tests -q

# BatteryLab
conda create -n kaifa_battery python=3.11 pip -y
conda run -n kaifa_battery python -m pip install -r BatteryLab/requirements.txt
conda run -n kaifa_battery python -m pytest BatteryLab/tests -q
```

KiCad 部分需要 KiCad 10 与 `kicad-cli`，通过 `$env:KICAD_CLI` / `$env:KICAD_PYTHON` 指向安装目录，
不硬编码本机路径。完整步骤见 [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md)。

---

## 9. 已知局限与硬件验证路线

**主要局限**

1. **0 项硬件实测、0 台真实仪器**；全部为 SPICE / 行为模型 / 解析 / EDA / 虚拟仪器结果。
2. **PowerLab**：12→9 V（0.5278 V）与 12→16 V（0.5015 V）在 660 µF 下仍超 0.50 V；
   增益裕度无 −180° 交越，状态 NOT_RESOLVED；同步 Buck 开关级 BLOCKED。
3. **BatteryLab**：Charger V3 仍有 1 条 `HIDRV_GATE` 未连接；两板均不可投板；
   ERC 剩余 102 条 warning（59+43）、DRC 各 1 条 `lib_footprint_mismatch`；未做热/EMI/阻抗实测。
4. **TestLab**：12 条硬件项 BLOCKED；4 条 FAIL 未修限值；不确定度为虚拟仪器规格预算。
5. 无 EMC、SI/PI、振动、环境与车规认证；无固件与真实电池运行。

**硬件验证路线**：[Hardware_Validation_Roadmap.md](docs/final_acceptance/Hardware_Validation_Roadmap.md)
（HIDRV 人工调整 → DRC/网表复核 → 打样 → 上电限流 → 单板测试大纲 →
用实测数据回填模型与 BOM 认定）。

---

## 10. 目录、许可与第三方

```
Electronics-Engineering-Portfolio/
├── PowerLab/                 # SPICE 电源仿真 + KiCad 原理图/PCB + BOM/DFMEA/热
├── BatteryLab/               # BMS/充电芯片应用 + 四层 PCB + V3 收尾证据
├── TestLab/                  # PyVISA-sim 自动化测试 + 追溯 + HTML 报告
├── docs/
│   ├── final_acceptance/     # 13 份最终交付（验收/矩阵/简历/演示/路线）
│   ├── screenshots/          # 原生 EDA / 仿真截图
│   ├── EVIDENCE_INDEX.md     # 证据索引
│   ├── RAW_DATA_ARCHIVE_INDEX.md  # 原始大文件索引与 SHA256（数据不入库）
│   └── REPRODUCIBILITY.md
├── known_limitations.md
└── THIRD_PARTY_NOTICES.md
```

- **许可**：本人原创及 AI 辅助代码采用 MIT；第三方代码、数据、SPICE 模型、封装与工具保留各自许可证，
  见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- **AI 辅助**：代码整理与文档撰写使用 AI 辅助；所有数值由仓库内脚本在本机实际计算。
- **隐私**：仓库不含密钥、Token、账号、邮箱或个人绝对路径（上传前已扫描）。
- **原始数据**：`results/` 下的 63–77 MB 波形等大文件不随仓库分发，
  保留在本地证据目录并登记 SHA256，见 [RAW_DATA_ARCHIVE_INDEX.md](docs/RAW_DATA_ARCHIVE_INDEX.md)。
