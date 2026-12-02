# 原始实验数据归档索引（不入 Git）

> 目的：在**不删除唯一原始证据**的前提下，让 63–77 MB 的 SPICE 波形等大文件不进入 GitHub，
> 同时保留可核验的文件清单、体积与 SHA256。
>
> 结论：**不需要 Git LFS**。全部大文件都在 `.gitignore` 的 `results/` 与 `data/raw/` 下，
> 仓库历史中最大 blob 仅 **0.91 MB**，无超过 GitHub 100 MB 单文件限制的对象。

## 1. 归档策略

| 层 | 内容 | 位置 | 是否入库 |
|---|---|---|---|
| 原始层 | `waveform.csv` / `.csv.gz`、SPICE 原始输出、CALCE 原始压缩包 | 本地 `PowerLab/results/`、`BatteryLab/results/`、`BatteryLab/data/raw/` | **否**（`.gitignore`） |
| 索引层 | 文件相对路径、字节数、MB、SHA256 | `docs/raw_archive_index.csv`、本文件 | 是 |
| 结果层 | `audit_report.json`、`loop_summary.json`、`routing_metrics.json`、ERC/DRC JSON | 本地 `results/`（按复现命令重生成）；关键件另存 `hardware/*/release/` | 部分 |
| 展示层 | 降采样/截图、Bode、PCB SVG、HTML 报告 | `docs/screenshots/`、`hardware/.../release/`、`reports/` | 是 |

原始文件**未移动、未删除、未压缩覆盖**；如需迁移到独立磁盘，请先复制并复核 SHA256 再删除源文件。

## 2. 索引汇总（2026-12-02 实测）

- 纳入索引的门槛：单文件 **> 10 MB**；
- 合计：**152 个文件，6.01 GB**；
- 完整清单：[raw_archive_index.csv](raw_archive_index.csv)（字段 `relative_path,size_bytes,size_mb,sha256`）。

| 目录 | 文件数 | 体积 |
|---|---:|---:|
| `PowerLab/results/` | 141 | 5763.2 MB |
| `BatteryLab/results/` | 9 | 361.9 MB |
| `BatteryLab/data/raw/` | 2 | 26.2 MB |

### 最大文件示例

| 相对路径 | 大小 | SHA256（前 16 位） |
|---|---:|---|
| `PowerLab/results/nonideal_buck/run_20261125_131549_efbd1daf/waveform.csv` | 77.39 MB | `71210D1A9A7E3A2A` |
| `PowerLab/results/nonideal_buck/run_20261125_133303_c4498dfa/waveform.csv` | 77.39 MB | `71210D1A9A7E3A2A` |
| `PowerLab/results/nonideal_buck/run_20261125_131243_465a1198/waveform.csv` | 76.24 MB | `82042DEE7B33F1CC` |
| `BatteryLab/results/stage9/system_protection/protection_20261126_173438_1e53b2/waveform.csv` | 62.22 MB | 见 CSV |
| `BatteryLab/results/system_spice/integrated_nominal_20261126_172452_cb19d4/waveform.csv` | 53.41 MB | 见 CSV |

## 3. 校验方法

```powershell
# 单文件
Get-FileHash PowerLab/results/nonideal_buck/run_20261125_131549_efbd1daf/waveform.csv -Algorithm SHA256

# 批量复核（与 CSV 对照）
Import-Csv docs/raw_archive_index.csv | ForEach-Object {
    $h = (Get-FileHash $_.relative_path -Algorithm SHA256).Hash
    if ($h -ne $_.sha256) { Write-Output "MISMATCH: $($_.relative_path)" }
}
```

## 4. 为什么不需要 Git LFS

- 全部大文件均被 `.gitignore` 排除，`git ls-files` 中不存在 `waveform.csv`；
- 四个仓库历史中最大 blob：PowerLab 0.12 MB、BatteryLab 0.91 MB、TestLab 0.12 MB、Portfolio 0.91 MB；
- 无任何历史对象超过 GitHub 的 100 MB 单文件硬限制，因此**无需重写历史或迁移 LFS**。

若未来确需把原始波形纳入版本管理，可使用 LFS：

```powershell
git lfs install
git lfs track "*.csv" "*.csv.gz"
git add .gitattributes
git add <目标波形文件>
git commit -m "data: track raw waveform via LFS"
```

> 额度提示：GitHub 免费账户的 LFS 存储/流量额度有限（以账户当前套餐页面为准）。
> 本仓库 6.01 GB 原始数据会显著超出免费额度，**不建议**上传；保留本地 + SHA256 索引更合适。

## 5. 可复现性

仓库保留生成脚本与配置，原始数据可按 README 的复现命令在本地重新生成：

```powershell
conda run -n kaifa_power python -m pytest PowerLab/tests -q
Set-Location PowerLab; conda run -n kaifa_power python -m scripts.hw_audit_demo; Set-Location ..
conda run -n kaifa_battery python -m pytest BatteryLab/tests -q
```

重跑得到的新运行目录会使用新的 `run_<时间>_<哈希>` 名称，不覆盖历史结果。
