# 面试指南（TestLab 第二阶段）

## 一句话介绍

在原有 SCPI/PyVISA-sim 测试框架上增量建设统一 PCBA 验证平台，用一份可执行大纲同时服务
PowerLab Buck、BatteryLab BMS 与充电板，并强制区分模型、导入数据和真实硬件。

## 可讲的技术点

1. **规格与需求先行**：3 份 DUT YAML、40 条需求、55 个用例，限值必须带来源。
2. **状态语义**：PASS/FAIL/ERROR/BLOCKED/SKIP 互斥；BLOCKED 不允许被模型 PASS 覆盖。
3. **追溯链**：Requirement→Case→Execution→Result→Issue，报告与 xlsx 同源。
4. **通过率口径**：PASS/(PASS+FAIL)，BLOCKED 不计入；覆盖率单列。
5. **真实失败保留**：PowerLab 动态超限不修限值，生成 ISSUE-PL-001~004。
6. **测量可信度**：不确定度预算 + 固定种子重复性 + 长时间运行，明确虚拟属性。
7. **安全边界**：真实仪器需双重环境变量授权与电压/电流上限，默认仅仿真。

## 可能被追问

- 为什么 78 个 PASS 但覆盖率只有 70.00%？
  因为 12 项硬件/设计缺失需求被 BLOCKED，且分母包含仅硬件需求。
- 哪些结论不能写进简历？所有真实精度、保护时间、温升、效率实测。
- 如何证明没有伪造？查看 `results/stage2/stage2_v3_20261202/executions.jsonl` 与
  `reports/stage2/stage2_v3_20261202/report.html`。
