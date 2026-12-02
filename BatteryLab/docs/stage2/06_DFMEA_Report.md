# 任务七：BMS 与充电系统 DFMEA 及故障注入

> S/O/D 为项目评审打分（1-10），不是量产失效率数据；不声称满足 AIAG-VDA 正式认证。

## 1. DFMEA 主表（按 RPN 排序）

| ID | 功能 | 失效模式 | 局部影响 | 系统影响 | S | O | D | RPN | 等级 | 建议措施 | 验证状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DFMEA-13 | ADC | ADC 卡死/漂移 | 电压电流错误 | 保护失效 | 8 | 3 | 7 | 168 | HIGH | 增加 pack != sum(cells) 合理性检查 | NOT_VERIFIED |
| DFMEA-06 | 温度监测 | 过温未降额/断开 | 局部过热 | 热失控 | 8 | 4 | 5 | 160 | HIGH | 多点 NTC + 硬件温控 | SIMULATED |
| DFMEA-05 | 短路保护 | 短路时电流抑制慢 | 瞬时功率尖峰 | 器件炸裂 | 9 | 3 | 5 | 135 | HIGH | 独立模型 0.871 µs vs 系统 119.8 µs 的差异必须如实标注 | SIMULATED |
| DFMEA-11 | 电流检测 | Shunt 异常（开路/漂移） | 电流误差 | SOC/保护误判 | 8 | 4 | 4 | 128 | HIGH | 改用低 TCR/更大封装；增加冗余检测 | NOT_VERIFIED |
| DFMEA-15 | 均衡 | 均衡电路异常（常开/过热） | 局部过热/过均衡 | 电芯损伤 | 7 | 3 | 6 | 126 | HIGH | 外部 47 Ω 改 1 W；增加均衡温度上限 | NOT_VERIFIED |
| DFMEA-16 | 充电反馈 | VFB 分压开路 | 充电电压失控 | 过充 | 9 | 2 | 7 | 126 | HIGH | 增加独立过压比较器/二次保护 | NOT_VERIFIED |
| DFMEA-03 | 充电电流 | 充电过流未限制 | MOSFET/电芯过热 | 起火风险 | 8 | 3 | 5 | 120 | HIGH | 增加独立保险丝/二级保护 | SIMULATED |
| DFMEA-09 | 功率开关 | MOSFET 短路 | 无法断开 | 持续过流 | 10 | 2 | 6 | 120 | HIGH | 增加独立硬件二级保护/熔断器 | ANALYSIS_ONLY |
| DFMEA-01 | 电芯电压监测 | 单体过压未断开 | 单体 >4.25 V | 热失控风险 | 9 | 3 | 4 | 108 | HIGH | 校准 + 双重阈值 + 硬件二级保护 | SIMULATED |
| DFMEA-17 | 供电 | 输入过压/欠压 | 控制器损坏 | 功能丧失 | 7 | 3 | 5 | 105 | HIGH | 增加 SMBJ18A TVS 与保险丝 | NOT_VERIFIED |
| DFMEA-04 | 放电电流 | 放电过流未断开 | MOSFET 过热 | 线束/连接器损坏 | 8 | 3 | 4 | 96 | MEDIUM | 铜宽与保险丝协同 | SIMULATED |
| DFMEA-12 | 电芯采样 | 采样线断开 | 单体电压丢失 | 过充/过放 | 8 | 4 | 3 | 96 | MEDIUM | 增加断线检测电流源 | SIMULATED |
| DFMEA-02 | 电芯电压监测 | 单体欠压未断开 | 单体 <2.80 V | 过放损伤 | 7 | 3 | 4 | 84 | MEDIUM | 采样线断检测 + 休眠电流评估 | SIMULATED |
| DFMEA-07 | 温度监测 | NTC 开路 | 读数异常 | 保护误动/拒动 | 7 | 4 | 3 | 84 | MEDIUM | 上拉/下拉偏置使开路可辨识 | SIMULATED |
| DFMEA-10 | 功率开关 | MOSFET 开路 | 无法充放电 | 功能丧失 | 6 | 3 | 4 | 72 | MEDIUM | 自检脉冲 | NOT_VERIFIED |
| DFMEA-14 | 通信 | I2C 中断 | 上位机失联 | 无法监控 | 6 | 4 | 3 | 72 | MEDIUM | 看门狗 + 安全默认状态 | SIMULATED |
| DFMEA-08 | 温度监测 | NTC 短路 | 读数极端 | 误判过温/低温 | 7 | 3 | 3 | 63 | MEDIUM | 双 NTC 冗余 | SIMULATED |

## 2. 可模拟故障注入结果

| 故障 | 响应时间 ms | 检出故障 | 最终状态 | 恢复策略 | 状态 |
|---|---|---|---|---|---|
| cell_overvoltage | 71.0 | ['CELL_OVERVOLTAGE'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| cell_undervoltage | 121.0 | ['CELL_UNDERVOLTAGE'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| charge_overcurrent | 521.0 | ['CHARGE_OVERCURRENT'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| discharge_overcurrent | 221.0 | ['DISCHARGE_OVERCURRENT'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| short_circuit | 26.0 | ['SHORT_CIRCUIT'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| over_temperature | 2022.0 | ['CHARGE_HIGH_TEMPERATURE', 'OVER_TEMPERATURE'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| under_temperature_charge | 2022.0 | ['UNDER_TEMPERATURE_CHARGE'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| ntc_open_invalid | 20.0 | ['MEASUREMENT_INVALID'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| ntc_short_extreme | 2022.0 | ['CHARGE_HIGH_TEMPERATURE', 'OVER_TEMPERATURE'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| cell_sample_open_nan | 20.0 | ['MEASUREMENT_INVALID'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |
| communication_timeout | 50.0 | ['MEASUREMENT_INVALID'] | LATCHED | 故障消失后 request_recovery + all-clear 5.0 s 保持 | SIMULATED |

## 3. 关键结论

- 共 17 项失效模式，HIGH RPN 10 项。
- 短路/过流/过压/欠压/过温/采样断线/通信超时均能在控制器模型中检出并锁存。
- 检测缺口：ADC 卡死/漂移目前没有 pack≠sum(cells) 合理性检查；均衡常开故障没有独立检测；VFB 开路只能分析。
- 保护响应：独立模型 0.871 µs，系统模型 119.8 µs；DFMEA 中必须使用系统值评估安全影响。

## 4. 验证边界

- S/O/D 为项目评审打分，缺少现场失效率与产线数据。
- MOSFET 短路/开路、VFB 开路、输入过压只能做分析，未做器件级注入。
- 控制器注入使用确定性行为模型，不含 ADC 噪声、通信丢包与 EMC。
