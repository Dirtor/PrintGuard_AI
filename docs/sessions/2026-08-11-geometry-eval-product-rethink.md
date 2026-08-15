# PrintGuard 会话纪要：几何诚实化、外部评测与产品重思

**整理日期：** 2026-08-11  
**覆盖工作日：** 2026-08-08 → 2026-08-11  
**仓库：** `printguard-ai`  
**相关设计：** `docs/superpowers/specs/2026-08-08-stl-geometry-honesty-eval-hardening-design.md`

---

## 1. 背景与目标

此前 STL 配对评测暴露了多项问题（力学不看外形、ASCII STL 面数错误、SciRep MAE 偏高等）。用户选定方案后批准设计并开工；随后补上官方 dogbone、自行搜集外部数据做 battery 测试；最后用户给出目标产品流程，要求重新思考问题优先级。

---

## 2. 已锁定的技术决策（2026-08-08）

| 问题 | 选择 | 决策 |
|------|------|------|
| `P_triangle_count_bug` | A | ASCII / 二进制分流解析面数，无新依赖 |
| 力学忽略几何 | C | 力学数值仍只吃 PrintParams；用简单几何启发式调**置信度** + 外推文案 |
| SciRep MAE 高 | B | 先用文档化默认参数做完整评测，本轮不重训、不掺 SciRep |
| open-FDM 虚高 | B | 固定 `eval_splits.json` holdout |
| `wall_thickness` | A | API/UI 上限改为 **12** |
| pattern remap | B | 模型仍 `grid\|honeycomb`；保留 raw + 中央映射表 |
| dogbone | A | 用户手动下载官方 STL |
| Joanna | A | 仅进 `geometry_smoke`，不算力学 GT |

用户补充确认：

1. 异形降置信用**简单几何启发式**（非仅文案）。  
2. 官方 dogbone **会**手动下载。

---

## 3. 已实现内容

### 3.1 STL 几何解析

**文件：** `services/ml/features/geometry.py`

- ASCII：统计 `endfacet`，解析 vertex → bbox / extents / aspect / 体积  
- 二进制：校验 `84 + 50·n == filesize` 后再读面数  
- 失败时 `triangle_count=0` + `parse_warning`，不再出现「几百字节 → 数亿面」

### 3.2 试样启发式 → 置信度

**文件：** `services/api/ml/specimen.py`  
**接线：** `services/api/app/services/prediction_service.py` → `attach_mechanical`

- `specimen_likeness`: `high | medium | low`（对照 ASTM D638 Type IV 包络）  
- 置信度乘子：high×1.0 / medium×0.85 / low×0.65，夹到 `[0.15, 1.0]`  
- likeness ≠ high 时追加风险点：  
  `Non-standard tensile specimen; mechanical values are parameter-only extrapolation`  
- 响应增加 `geometry_context`（顶层 + `mechanical` 内）

**重要：** 固定 `print_params` 时，换 STL **不改变**力学指标数值（有意为之）。

### 3.3 契约与映射

- `PrintParams.wall_thickness`：`le=12`；前端 `max=12`  
- `services/api/ml/infill_patterns.py`：`combs/triangle→honeycomb`，`lateral→grid`，未知→`grid` + `pattern_unmapped`

### 3.4 评测基建

| 产物 | 路径 |
|------|------|
| 固定划分 | `data/datasets/eval_splits.json` |
| 划分评测脚本 | `scripts/eval_mechanical_splits.py` |
| 外部 battery | `scripts/ad_hoc_dataset_battery.py` |
| 官方 dogbone | `data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_official.stl` |

测试：`tests/api/test_geometry.py`、`test_specimen.py`、`test_infill_patterns.py` 等，相关用例曾 **17 passed**。

---

## 4. 评测结果摘要

### 4.1 力学（ModelRouter）

| 数据集 | n | Tensile 误差 | 备注 |
|--------|---|----------------|------|
| Open FDM holdout | 14 | MAE **1.61** | 固定 split |
| APMonitor 新鲜 CSV | 70 | MAE **2.24** | 与 open FDM 同源，偏乐观 |
| Ogunsanya Table2 摘录 | 10 | MAE **3.37** | 样本少，可能进过训练 |
| SciRep 2024 Appendix B | 180 | MAE **14.27** | 外部真值 + 默认参数标注 |
| UAV PLA 验证打印 | 5 | \|err\|≈**13.0**（预测 33.3 vs GT≈46.3） | 新外部点；walls→wall_thickness 映射 |

### 4.2 几何 / 置信度（同 PLA 默认参数）

| STL | likeness | confidence | tensile |
|-----|----------|------------|---------|
| 官方 dogbone | high | 0.500 | 32.242 |
| approx dogbone | high | 0.500 | 32.242 |
| cube / joanna / ice_cube / 多数校准件 | low | 0.325 | 32.242 |
| **Tollerance test.stl** | **medium** | **0.425** | 32.242 |

官方 dogbone 外形约 **115×19×4 mm**，与包络一致，无需改阈值；`eval_splits` 已 `provisional: false`。

### 4.3 续测（2026-08-11）用到的本地资产

- `~/Downloads/Test+Printe+/`：8 个校准 STL（Bridge / Overhang / Wall…）  
- `~/Desktop/WAICY/ice cube.stl`  
- `~/Downloads/caxton_dataset_*.csv`（全量约百万行；仓库内仅 5k 抽样）  
- **未找到** Mendeley PETG 因子表 `10.17632/zvt28hz3kf` 的 xlsx/csv

### 4.4 网络限制（本机）

| 主机 | 现象 |
|------|------|
| `zenodo.org` | DNS → `0.0.0.0` |
| `raw.githubusercontent.com` | DNS → `0.0.0.0` |
| jsDelivr / apmonitor.com | 可用（UAV CSV、APMonitor 表） |
| Mendeley 页面 | HTML 可开，文件 blob 难 curl |

---

## 5. 当时列出的四个问题与「怎么解决」（评测视角）

### 5.1 力学不看 STL（拉伸全相同）

- **根因：** `ModelRouter` 特征只有切片参数；训练无「异形→拉伸」标签。  
- **评测期建议：** 保持参数力学 + 文案诚实；勿硬塞 mesh 改拉伸。  
- **已做：** 异形降置信 + 外推风险点。

### 5.2 CAXTON 对不上产品

- **根因：** 标签是 flow%/feed%/z_offset/温度 + 喷嘴图，无 STL、无拉伸 GT。  
- **建议：** 剔出力学评测；仅当未来做视觉监控再用。  
- **勿做：** 把 feed_rate% 映射成 print_speed mm/s 当正式分数。

### 5.3 `Tollerance test` 误判 medium

- **根因：** extents ≈ 100×25×2，撞上「长≥60 且细长比≥3」的 medium 规则。  
- **建议：** 收紧启发式，或校准件固定只做 geometry smoke；并加断言「校准件应为 low」。

### 5.4 PETG 因子表缺失

- **建议：** 用户把文件放到约定路径；或暂用 SciRep PETG 子集；重训为另一条线（本轮曾选先不重训）。

**当时建议落地顺序：** 收紧启发式 → CAXTON 标 out_of_scope → UI 标明力学不看外形 → PETG 到位再接 battery。

---

## 6. 产品愿景（用户重述）与问题重排

### 6.1 目标用户流程

```text
注册/登录
  → 设置：添加打印机型号（可多台，如「拓竹 A1」）
  → 按机型自动预填 layer height / thickness / print speed 等
使用时
  → 上传 STL
  → 选择本次打印机
  → 填写材料（如 PLA）
  → 模型分析
```

### 6.2 现状差距

- 站点仍近似：**匿名 + 手填大量 PrintParams + 上传文件**  
- **无**账号体系、**无**打印机档案、**无**机型预设库  

### 6.3 用产品语言重排「真问题」

| 优先级 | 问题 | 含义 |
|--------|------|------|
| **P0** | 无账号 / 无机型档案 | 描述的主流程尚不存在 |
| **P0** | 分析输入过重 | 应变成：STL + `printer_id` + `material`（+ 可选覆盖） |
| **P0** | 报告叙事错位 | 需区分「外形/可打印性风险」与「材料/工艺性能估计」 |
| **P1** | 默认用 ASTM 试样启发式压置信 | 日常功能件几乎全是 low，与「选拓竹 A1 分析我的模型」冲突 |
| **P2** | 力学域偏移（SciRep/UAV MAE 大） | 模型准度，可并行，不挡 MVP |
| **P3** | CAXTON / 图像缺陷集 | 非本阶段主路径 |

### 6.4 信号应如何分工（产品向）

| 来源 | 应驱动什么 |
|------|------------|
| 打印机档案 + 材料 | 默认工艺参数、材料窗口、工艺/材料风险基线 |
| STL | 可打印性（细壁、悬垂、高宽比、体积、复杂度）与对应风险点 |
| 力学数值 | 诚实标为「该机型默认工艺 + 该材料下的材料性能估计」，**不假装随 STL 变** |

### 6.5 与已实现方案的关系

| 保留 | 调整 | 延后 |
|------|------|------|
| 正确 STL 解析、wall≤12、pattern 映射、评测拆分 | 试样 likeness **不宜**再当默认置信度主逻辑 | 为评测抠 PETG Mendeley、硬接 CAXTON |
| 机型/材料预设方向（待建） | UI/报告拆分外形风险 vs 材料估计 | 立刻让拉伸数值跟 mesh 变 |

### 6.6 待用户确认的问题（未答）

用户点「分析」后，报告**首先**应是：

- **A.** 打印机 + 材料 + STL 的**打印失败风险**（翘曲、细结构、悬垂等）  
- **B.** **力学性能估计**（拉伸等）为主  
- **C.** 两者都要，分区展示  

---

## 7. 关键产物索引

| 类型 | 路径 |
|------|------|
| 设计 spec | `docs/superpowers/specs/2026-08-08-stl-geometry-honesty-eval-hardening-design.md` |
| STL 配对报告 | `data/raw/external/stl_paired_candidates/TEST_REPORT.md` |
| 外部 battery | `data/raw/external/ad_hoc_eval/TEST_REPORT.md` |
| 续测报告 | `data/raw/external/ad_hoc_eval/TEST_REPORT_CONTINUED.md` |
| 划分结果 JSON | `data/raw/external/stl_paired_candidates/results/eval_splits_results.json` |
| Battery JSON | `data/raw/external/ad_hoc_eval/results/ad_hoc_battery.json` |
| 续测 JSON | `data/raw/external/ad_hoc_eval/results/continued_battery.json` |
| 数据集目录 | `data/raw/external/stl_paired_candidates/CATALOG.md` |

### 常用命令

```bash
PYTHONPATH=. /usr/bin/python3 -m pytest \
  tests/api/test_geometry.py \
  tests/api/test_specimen.py \
  tests/api/test_infill_patterns.py \
  tests/api/test_predict_endpoint.py -q

PYTHONPATH=. /usr/bin/python3 scripts/eval_mechanical_splits.py
PYTHONPATH=. /usr/bin/python3 scripts/ad_hoc_dataset_battery.py
```

---

## 8. 一句话结论

技术侧已修好 STL 解析、评测拆分和「力学=参数 + 几何只调置信」；外部力学仍有约 **13–14 MPa** 域偏移。按用户描述的**打印机档案 + STL + 材料**产品，下一阶段重心应从「试样评测启发式 / CAXTON」转到 **账号与机型预设、分析输入简化、以及报告中外形风险与材料估计的诚实分区**；试样降置信的默认策略建议在产品向设计里重新裁定。

---

*本文档由会话内容整理，供对齐与后续立项使用。*
