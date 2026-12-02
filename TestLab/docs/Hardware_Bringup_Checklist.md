# 硬件 Bring-up 检查清单

> 适用于未来真实样机；当前全部未执行。

| # | 检查项 | 方法 | 通过判据 | 状态 |
|---|---|---|---|---|
| 1 | 外观与来料 | 目检、丝印、极性 | 无破损、型号与 BOM 一致 | NOT_VERIFIED |
| 2 | 短路检查 | 万用表测 VIN-GND、VOUT-GND | 无短路，阻值符合设计 | NOT_VERIFIED |
| 3 | 电源轨 | 限流上电，测 3.3 V/REGN/VCC | 在规格范围内 | NOT_VERIFIED |
| 4 | 静态电流 | 空载测输入电流 | 不超过设计上限 | NOT_VERIFIED |
| 5 | 通信 | I2C/SCL/SDA 扫描或 UART | 能识别芯片/无总线锁死 | NOT_VERIFIED |
| 6 | 保护阈值 | 标准源/负载缓慢逼近 | 按规格动作并可恢复 | NOT_VERIFIED |
| 7 | 温升 | 热电偶/热像仪 | 关键器件≤降额限值 | NOT_VERIFIED |
| 8 | 纹波/动态 | 示波器、电子负载 | 满足测试大纲限值 | NOT_VERIFIED |
| 9 | 替代料 | 换料复测关键项 | 差异在允许范围内 | NOT_VERIFIED |