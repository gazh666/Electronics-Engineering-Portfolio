# 故障验证报告（行为模型注入）

> 验证对象为 `protection.ProtectionController` 行为模型，不是硬件故障注入板。

## 1. 注入条件与结果

| 故障 | 注入量 | 检测阈值/延时 | 响应 ms | 锁存故障 | 恢复策略 | 状态 |
|---|---|---|---|---|---|---|
| 单体过压 | 4.30 V | OVP 4.25 V / 20 ms | 71.0 | CELL_OVERVOLTAGE | 故障消失 + 5 s 保持 | SIMULATED |
| 单体欠压 | 2.70 V | UVP 2.80 V / 50 ms | 121.0 | CELL_UNDERVOLTAGE | 故障消失 + 5 s 保持 | SIMULATED |
| 充电过流 | -2.0 A | 1.5 A / 500 ms | 521.0 | CHARGE_OVERCURRENT | 故障消失 + 5 s 保持 | SIMULATED |
| 放电过流 | 4.5 A | 4.0 A / 200 ms | 221.0 | DISCHARGE_OVERCURRENT | 故障消失 + 5 s 保持 | SIMULATED |
| 短路 | 9.0 A | 8.0 A / 5 ms | 26.0 | SHORT_CIRCUIT | 故障消失 + 5 s 保持 | SIMULATED |
| 过温 | 70 °C | 65 °C / 2 s | 2022.0 | OVER_TEMPERATURE | 降温 + 5 s 保持 | SIMULATED |
| 低温充电 | -5 °C | 0 °C / 2 s | 2022.0 | UNDER_TEMPERATURE_CHARGE | 回温 + 5 s 保持 | SIMULATED |
| NTC 开路 | measurement_valid=False | 立即 | 20.0 | MEASUREMENT_INVALID | 有效后 + 5 s | SIMULATED |
| NTC 短路 | 150 °C | 65 °C / 2 s | 2022.0 | OVER_TEMPERATURE | 降温 + 5 s | SIMULATED |
| 电芯采样断 | NaN | 立即 | 20.0 | MEASUREMENT_INVALID | 有效后 + 5 s | SIMULATED |
| 通信超时 | 时间戳 0 | 50 ms | 50.0 | MEASUREMENT_INVALID | 恢复通信 + 5 s | SIMULATED |

## 2. 无法用控制器注入的故障

- MOSFET 短路/开路：需要器件级或电源级故障注入；当前只用 SPICE 分析，状态 ANALYSIS_ONLY。
- VFB 分压开路：需要充电器闭环/硬件注入；当前为分析，状态 ANALYSIS_ONLY。
- 输入过压/欠压：BQ24610 ACOV 32 V 为 Datasheet 行为，未做芯片级注入。
- 均衡常开：需要短路均衡 FET 或外部电阻，行为模型未覆盖，状态 NOT_VERIFIED。

## 3. 边界

- S/O/D 为项目评审打分，缺少现场失效率与产线数据。
- MOSFET 短路/开路、VFB 开路、输入过压只能做分析，未做器件级注入。
- 控制器注入使用确定性行为模型，不含 ADC 噪声、通信丢包与 EMC。
- 注入步长 1 ms，响应时间按首个 ≤1 ms 采样点记录，真实芯片时序需示波器实测。
