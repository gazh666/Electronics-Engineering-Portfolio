# 版本发布说明（工程原型，非产品发布）

> 日期：2026-12-02
> 版本标签建议：`v3.0-engineering-prototype`
> 结论：**ACCEPTED WITH LIMITATIONS**。未执行 git commit / push / GitHub Release（需用户确认）。

## 1. 本轮变更

### BatteryLab
- 新增 KiCad 10 兼容层 `eda_tools/kicad_compat.py`，修复 `PCB_VIA.GetWidth` 断言；
- 完成 BMS V3（361 走线 / 63 过孔 / 0 unconnected）与 Charger V3（376 / 58 / 1 unconnected）布局布线；
- RS1 改为 Vishay WSK2512R0100FEA（10 mΩ ±1% ±35 ppm/°C 1 W 四端）；R101–R105 改为 Yageo RC2512FK-0747RL（47 Ω ±1% 1 W 2512）；
- 重算电流误差预算：WCCA 31.979 mA / RSS 25.195 mA；
- 47 Ω 最坏功耗 200.6 mW → 1 W 的 20.1%，降额 PASS；
- 导出 V3 Gerber / 钻孔 / BOM（均标注 NOT APPROVED FOR MANUFACTURING）。

### PowerLab
- 新增 `docs/Dynamic_Optimization_Report.md`、`docs/Synchronous_Buck_Debug_Report.md`；
- 输出输出电容扫描：660/820/1000 µF 对 12→9 / 12→16 阶跃的影响；
- 澄清 94.8808%（25 °C, 330 µF, 68 µH）与 92.08%（85 °C 解析）不可拼接；
- 增益裕度结论：1 Hz–1 MHz 无 −180° 交越，GM 无定义，保持 NOT_RESOLVED。

### TestLab
- DUT 规格更新到 BatteryLab V3 与 PowerLab 最新运行；
- 复跑 94 条执行：78 PASS / 4 FAIL / 12 BLOCKED（与上一轮一致）；
- 4 条 FAIL 均为 PowerLab 动态项（100 µF / 330 µF 版本），12 条 BLOCKED 保持。

## 2. 新增/更新交付物

- `final_acceptance/Defect_Closure_Matrix.xlsx`
- `final_acceptance/Design_Version_and_Condition_Matrix.xlsx`
- `final_acceptance/Release_Notes.md`（本文件）
- `final_acceptance/Hardware_Validation_Roadmap.md`
- `PowerLab/docs/Dynamic_Optimization_Report.md`
- `PowerLab/docs/Synchronous_Buck_Debug_Report.md`
- `docs/raw_archive_index.csv`、`docs/RAW_DATA_ARCHIVE_INDEX.md`（152 个大文件 / 6.01 GB / SHA256）

## 3. 仍存在的阻断项

1. Charger V3 `HIDRV_GATE` 1 条未连接（OPEN）→ 不可投板；
2. PowerLab 12→9 / 12→16 输入阶跃在 660 µF 下仍 FAIL（0.5278 / 0.5015 V）；
3. 同步 Buck 开关级模型 BLOCKED（Timestep too small）；
4. 增益裕度 NOT_RESOLVED（无 −180° 交越）；
5. 12 条 TestLab 硬件项 BLOCKED（无样机/仪器）；
6. 全部硬件结论未做来料、焊接、上电与实测。

## 4. 提交建议（未执行）

建议按项目拆分提交，避免把结果目录与源码混在一起：

```
BatteryLab:
feat(pcb): finalize V3 engineering prototype and KiCad 10 compatibility

PowerLab:
feat(power): document dynamic optimization and design verification

TestLab:
feat(test): integrate V3 DUT specifications and regression evidence

Electronics-Engineering-Portfolio:
docs: publish engineering portfolio and final acceptance evidence
```

> 远程仓库：只有 `Electronics-Engineering-Portfolio` 配置了 `origin`
> （https://github.com/gazh666/Electronics-Engineering-Portfolio.git，分支 `main`）。
> PowerLab / BatteryLab / TestLab 当前无 remote，只能本地提交；如需发布需先由用户配置远程。
> 未经用户确认，不执行 `git commit` / `git push` / GitHub Release。
