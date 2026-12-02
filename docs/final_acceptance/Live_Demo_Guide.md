# 现场演示指南（10–15 分钟，可移植）

> 目标：在面试现场用相对路径/环境变量复现关键结论，不依赖本机绝对路径。
> 原则：先跑最小验证，再打开证据；主动说明“仿真/模型/EDA，不是实测”。

## 0. 开场（30 秒）

“这三个项目分别覆盖电源仿真、BMS/充电硬件设计与自动化测试。所有数字都能现场重跑；
没有真实样机和仪器，所以我不会把它们说成实测。”

## 1. 环境（提前确认，1 分钟）

```powershell
conda env list
# kaifa / kaifa_power / kaifa_battery 三个环境
```

所有命令在**仓库根目录**执行；`conda run -n <env>` 不依赖本机 python 绝对路径。
若环境未装好，直接打开预生成证据（第 5 节），不要现场装依赖。

## 2. PowerLab：仿真与环路（3 分钟）

```powershell
conda run -n kaifa_power python -m pytest PowerLab/tests -q
conda run -n kaifa_power python -m scripts.hw_audit_demo --help   # 查看参数
Set-Location PowerLab
conda run -n kaifa_power python -m scripts.hw_audit_demo
conda run -n kaifa_power python -m scripts.hw_loop_validation_demo
Set-Location ..
```

预期：

- `876 passed`
- `combo_C`（68 µH / 330 µF / 5 mΩ）：效率 `94.8808%`、纹波 `10.122 mVpp`、软启动过冲 `0.457982%`
- 负载阶跃 660 µF：`0.2031 V`（限 0.30 V），PM `59.99°`
- 输入阶跃 12→9 / 12→16（330 µF）：`0.5575 / 0.5427 V`，**仍 FAIL**，未改限值

讲解点：

1. 打开 `PowerLab/docs/evidence/hardware_audit_20261202_163313_396f00af/audit_report.json`，指出 `input_power_w=10.5313`、`output_power_w=9.9922`，手算 94.88%。
2. 指出 `94.88%`（25 °C SPICE）与 `92.08%`（85 °C 解析）是不同版本/温度，不可拼接（见 `final_acceptance/Design_Version_and_Condition_Matrix.xlsx`）。
3. 打开 `PowerLab/docs/Loop_Stability_Report.md`，说明 GM 为何是 `NOT_RESOLVED`（1 Hz–1 MHz 无 −180° 交越）。
4. 打开 `PowerLab/docs/Dynamic_Optimization_Report.md`，说明 1000 µF 只是仿真候选，未进 BOM。

## 3. BatteryLab：芯片、EDA 与阻断缺陷（4 分钟）

```powershell
conda run -n kaifa_battery python -m pytest BatteryLab/tests -q
Set-Location BatteryLab
& "$env:KICAD_PYTHON" -B -m scripts.verify_final_pcb BatteryLab_BMS_V3
& "$env:KICAD_PYTHON" -B -m scripts.verify_final_pcb BatteryLab_Charger_V3
Set-Location ..
```

若未设置 `KICAD_PYTHON`，用 KiCad 安装目录下的 `bin\python.exe`；这是 KiCad 自带解释器，属于工具链依赖，
不是硬编码工程路径。`KICAD_CLI` 同理。

预期：

- `605 passed`
- BMS V3：ERC 0 error、59 warning；DRC 0 error、0 unconnected；361 走线 / 63 过孔
- Charger V3：ERC 0 error、43 warning；DRC 0 error、**1 unconnected（HIDRV_GATE）**；376 走线 / 58 过孔

讲解点（最重要）：

1. 打开 `BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md`，说明“ERC/DRC 0 error 不等于可上电”。
2. 打开 `BatteryLab/docs/stage2/kicad_api_regression.json`，说明 KiCad 10 `PCB_VIA.GetWidth(layer)` 修复与保存/重载一致。
3. 打开 `01_Chip_Pin_Verification_Matrix.md`，58 项 0 不一致。
4. 打开第 11 号文档第 4 节，说明 HIDRV_GATE 为什么仍是 OPEN（唯一 0.811 mm 走廊 + 过孔无合法落点）。
5. 主动说：Shunt 已换 WSK2512R0100FEA（±1%/±35 ppm/°C），47 Ω 已换 RC2512 1 W；均为设计级，未实测。

## 4. TestLab：统一验证与追溯（3 分钟）

```powershell
conda run -n kaifa python -m pytest TestLab/tests -q
Set-Location TestLab
conda run -n kaifa python -m stage2.run_all --run-id demo_20261202
Set-Location ..
```

预期：

- `568 passed`
- `PASS 78 / FAIL 4 / BLOCKED 12`
- `pass_rate=95.12% coverage=70.00%`（可执行需求覆盖 100%，28/40）
- `TestLab/reports/stage2/demo_20261202/report.html`

讲解点：

1. 打开 `TestLab/reports/stage2/stage2_v3_20261202/summary.json`，指出每条执行都有 requirement_ids 与 status。
2. 打开 `TestLab/docs/Requirement_Traceability.xlsx`，展示 40 条需求与执行记录。
3. 4 条 FAIL 全部是 PowerLab 动态项（100 µF/330 µF 版本），12 条 BLOCKED 是无硬件项，**没有因 PCB 布线完成而转 PASS**。
4. 说明默认只仿真；真实仪器需两个环境变量 + SafetyLimits。

## 5. 时间不足时的 3 分钟版

```powershell
Get-Content final_acceptance/Engineering_Final_Audit.md -TotalCount 60
Get-Content final_acceptance/Defect_Closure_Matrix.md -TotalCount 20 -ErrorAction SilentlyContinue
Get-Content TestLab/docs/Verification_Report.md -TotalCount 40
```

再打开：

- `PowerLab/docs/evidence/hardware_audit_20261202_163313_396f00af/audit_report.json`
- `BatteryLab/docs/stage2/11_KiCad10_API_Compatibility_and_V3_Closure.md`
- `TestLab/reports/stage2/stage2_v3_20261202/report.html`

## 6. 常见现场问题

| 问题 | 回答 |
|---|---|
| 这是实测吗？ | 不是。SPICE/行为模型/EDA/软件测试；0 项硬件实测。 |
| 为什么 BatteryLab 不投板？ | BMS V3 已 0 unconnected；Charger V3 仍有 1 条 HIDRV_GATE 未布通，且两板未做硬件评审。 |
| 为什么 TestLab 有 FAIL？ | PowerLab 输入阶跃在 330 µF 下真实超限，保留问题单，未改限值。 |
| 你怎么证明没造假？ | 现场命令 + JSONL + 报告三者一致；所有结果带 run_id。 |
| 你会用真实仪器吗？ | 具备 SCPI/PyVISA 架构与安全网关设计能力，但本项目没有真实仪器，不声称操作经验。 |

## 7. 演示后收尾

- 不提交 Git、不改结果目录；
- 指出 `Known_Limitations.md` 与 `Project_Evidence_Index.md` 供面试官追问；
- 说明下一步是 Charger V3 局部重扇出 + 打样 + BMS 采集/保护实测。
