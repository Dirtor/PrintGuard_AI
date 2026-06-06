# PrintGuard AI Vertical MVP Design

## 1. Decision

PrintGuard AI 的第一期正式构建采用纵向 MVP，而不是先分别建设完整前端、完整后端或完整研究管线。

第一期目标是跑通一个可演示的最短产品闭环：

```text
Create print job
-> upload STL
-> enter slicer/material parameters
-> extract baseline geometry features
-> run rule-based risk prediction
-> show risk scores, reasons, and recommendations
```

这个版本的定位是 file-first printability risk prediction。它评估打印前风险，不承诺准确预测真实打印结果，也不做摄像头实时监控。

## 2. Product Goal

用户在开始 FDM 打印前，上传一个 STL 文件，输入基础切片和材料参数，系统返回：

- 成功概率估计
- 首层失败风险
- 层偏移风险
- 支撑坍塌风险
- 风险原因
- 可执行优化建议

第一期必须能支撑一次完整演示：从浏览器创建任务，到上传 STL，再到看到风险报告。

## 3. Target Users

第一期面向：

- 初学 3D 打印用户
- 学生和 STEM 项目
- 学校实验室
- hobby maker

产品语言应强调辅助判断和风险解释，而不是工业级预测精度。

## 4. Scope

### 4.1 Included

第一期包含：

- FastAPI 后端应用骨架
- Next.js 前端应用骨架
- 本地 SQLite 元数据存储
- 本地文件上传目录
- 创建打印预测任务
- 上传 STL 文件
- 输入材料和切片参数
- STL 基础几何特征提取
- 规则模型风险预测
- 风险原因和建议生成
- 前端展示任务状态、特征摘要和风险报告
- 最小自动化测试
- 本地开发启动说明

### 4.2 Excluded

第一期不包含：

- 摄像头监控
- 用户账号和权限
- 云部署
- PostgreSQL
- MinIO
- Redis
- Celery/RQ worker
- XGBoost/LightGBM 训练
- SHAP 解释
- 自动调用切片器
- 真实打印机控制
- 多打印机调度
- G-code 上传和解析
- 数据集导出

这些能力保留在后续阶段。第一期只做一个稳定、可演示、可扩展的产品骨架。

## 5. Architecture

第一期采用轻量模块化单体：

```text
apps/web
  Next.js dashboard

services/api
  FastAPI HTTP API
  SQLite persistence
  local upload storage

services/ml
  STL feature extraction
  rule-based prediction
  reasons and recommendations
```

第一期暂不引入异步队列。STL 特征提取和规则预测可以在 API 请求中同步完成，因为 MVP 文件和计算规模可控。架构仍应保留将来迁移到 worker 的边界：API 调用服务函数，服务函数调用 ML 包，ML 包不依赖 FastAPI。

## 6. Repository Layout

实现后仓库应具备以下结构：

```text
PrintGuard AI/
  apps/
    web/
      app/
      components/
      lib/
      package.json
      next.config.js
      tailwind.config.js
  services/
    api/
      app/
        main.py
        api/
        core/
        db/
        schemas/
        services/
      tests/
      pyproject.toml
    ml/
      printguard_ml/
        features/
        inference/
      tests/
      pyproject.toml
  storage/
    uploads/
  docs/
  README.md
```

`services/ml` 应保持为普通 Python 包，方便后续接入训练脚本、XGBoost、Open3D 和批量实验。

## 7. User Flow

### 7.1 Dashboard Entry

用户打开本地网页后直接看到任务创建表单和最近任务列表。第一期不做营销首页。

任务创建表单包含：

- job name
- material
- nozzle temperature
- bed temperature
- print speed
- layer height
- support density
- STL file

### 7.2 Submit Job

用户提交表单后：

1. 前端向后端发送任务参数。
2. 后端创建任务记录。
3. 前端上传 STL 文件。
4. 后端保存文件并记录元数据。
5. 前端调用分析接口。
6. 后端提取特征并生成预测。
7. 前端显示结果页面。

第一期可以把这些步骤封装成一个前端操作，但后端接口仍应保持分离，便于后续扩展。

### 7.3 Result View

结果页展示：

- 任务状态
- 上传文件名和大小
- 几何特征摘要
- 成功概率
- 三类失败风险
- Top reasons
- Recommendations
- 模型版本 `baseline-rules-v1`

风险展示应明确使用“risk”或“风险评估”，避免使用“will fail”一类确定性表达。

## 8. Backend API

第一期 API 使用 `/api` 前缀。

### 8.1 Create Job

```http
POST /api/jobs
```

Request:

```json
{
  "name": "benchy-test",
  "material": "PLA",
  "nozzle_temp": 205,
  "bed_temp": 60,
  "print_speed": 80,
  "layer_height": 0.2,
  "support_density": 15
}
```

Response:

```json
{
  "job_id": "uuid",
  "status": "created"
}
```

### 8.2 Upload STL

```http
POST /api/jobs/{job_id}/files/stl
```

Request: multipart form upload with `file`.

Response:

```json
{
  "job_id": "uuid",
  "file_id": "uuid",
  "file_type": "stl",
  "status": "uploaded"
}
```

### 8.3 Analyze Job

```http
POST /api/jobs/{job_id}/analyze
```

Response:

```json
{
  "job_id": "uuid",
  "status": "completed",
  "prediction_id": "uuid"
}
```

### 8.4 Get Job

```http
GET /api/jobs/{job_id}
```

Response:

```json
{
  "job_id": "uuid",
  "name": "benchy-test",
  "status": "completed",
  "created_at": "2026-05-30T12:00:00Z",
  "updated_at": "2026-05-30T12:01:00Z"
}
```

### 8.5 List Jobs

```http
GET /api/jobs
```

Response:

```json
{
  "jobs": [
    {
      "job_id": "uuid",
      "name": "benchy-test",
      "status": "completed",
      "created_at": "2026-05-30T12:00:00Z"
    }
  ]
}
```

### 8.6 Get Features

```http
GET /api/jobs/{job_id}/features
```

Response:

```json
{
  "geometry": {
    "model_height": 48.2,
    "bbox_x": 60.1,
    "bbox_y": 31.0,
    "bbox_z": 48.2,
    "surface_area": 1240.5,
    "volume": 9300.2,
    "overhang_ratio": 0.26,
    "thin_wall_count": 0,
    "surface_complexity": 0.71
  }
}
```

### 8.7 Get Prediction

```http
GET /api/jobs/{job_id}/prediction
```

Response:

```json
{
  "job_id": "uuid",
  "success_probability": 0.78,
  "risks": {
    "first_layer_failure": 0.32,
    "layer_shift": 0.18,
    "support_collapse": 0.41
  },
  "top_reasons": [
    {
      "code": "high_overhang_ratio",
      "message": "Large unsupported overhang areas increase support-related risk.",
      "related_feature": "overhang_ratio",
      "weight": 0.31
    }
  ],
  "recommendations": [
    {
      "action": "increase_support_density",
      "reason": "Support collapse risk is elevated."
    }
  ],
  "model_version": "baseline-rules-v1"
}
```

## 9. Data Model

第一期使用 SQLite，表结构应尽量贴近后续 PostgreSQL 设计。

### 9.1 print_jobs

Fields:

- id
- name
- status
- material
- nozzle_temp
- bed_temp
- print_speed
- layer_height
- support_density
- created_at
- updated_at

### 9.2 uploaded_files

Fields:

- id
- job_id
- file_type
- original_filename
- storage_path
- checksum
- size_bytes
- created_at

### 9.3 geometry_features

Fields:

- job_id
- model_height
- bbox_x
- bbox_y
- bbox_z
- surface_area
- volume
- overhang_ratio
- thin_wall_count
- surface_complexity
- feature_version
- created_at

### 9.4 predictions

Fields:

- id
- job_id
- success_probability
- first_layer_risk
- layer_shift_risk
- support_collapse_risk
- model_version
- created_at

### 9.5 prediction_reasons

Fields:

- id
- prediction_id
- reason_code
- message
- related_feature
- weight

### 9.6 recommendations

Fields:

- id
- prediction_id
- action
- reason

## 10. Status Model

第一期使用以下状态：

```text
created
uploaded
analyzing
completed
failed
```

后续阶段再拆分为 `analyzing_geometry`、`analyzing_gcode`、`predicting` 和 `monitoring`。

## 11. STL Feature Extraction

第一期优先使用 `trimesh`，因为它适合快速读取 STL 并计算基础几何特征。

### 11.1 Required Features

- bounding box dimensions
- model height
- surface area
- volume
- overhang ratio
- surface complexity

### 11.2 Approximate Features

`thin_wall_count` 第一版可以返回 `0` 或 `null`，并在前端标注为 later advanced geometry feature。不要伪造精确薄壁检测结果。

`overhang_ratio` 可以基于面法线和 45 度阈值做近似估计：

```text
downward-facing unsupported area / total surface area
```

如果 STL 无法解析，任务状态应变为 `failed`，并返回清晰错误。

## 12. Rule-Based Prediction

第一期模型版本固定为：

```text
baseline-rules-v1
```

输入：

- geometry features
- material
- nozzle_temp
- bed_temp
- print_speed
- layer_height
- support_density

输出：

- success_probability
- first_layer_failure
- layer_shift
- support_collapse
- reasons
- recommendations

### 12.1 First Layer Risk Signals

增加风险的条件：

- bed temperature missing or too low for material
- high first-layer equivalent speed based on print speed
- very small footprint area
- unusually large layer height

### 12.2 Layer Shift Risk Signals

增加风险的条件：

- high print speed
- tall model
- high surface complexity
- aggressive layer height and speed combination

第一期没有 G-code，因此 layer shift 只能作为低置信度风险评估。前端应避免暗示它已经分析了真实运动路径。

### 12.3 Support Collapse Risk Signals

增加风险的条件：

- high overhang ratio
- tall model
- low support density
- support density missing when overhang risk is high

### 12.4 Success Probability

成功概率从三类风险聚合得到：

```text
success_probability = 1 - weighted_average(risks)
```

输出范围必须 clamp 到 `[0, 1]`。

## 13. Frontend Design

第一期前端是应用界面，不做 landing page。

### 13.1 Layout

页面结构：

- top bar: product name and current MVP label
- left or top section: create job and upload form
- main section: latest result
- secondary section: recent jobs list

界面应偏向工具型 dashboard：信息密度适中，视觉克制，清楚展示输入、状态和结果。

### 13.2 Controls

表单控件：

- text input for job name
- select for material
- numeric inputs for temperatures, speed, layer height, support density
- file input for STL
- primary action button for analyze

风险结果：

- success probability as prominent metric
- three risk rows with percentage and severity color
- reasons list
- recommendations list
- feature table

### 13.3 Error States

前端必须处理：

- no STL selected
- invalid file type
- backend unavailable
- upload failed
- analysis failed
- no prediction yet

错误文案应说明下一步动作，不应只显示 raw exception。

## 14. Security and File Safety

第一期必须遵守：

- 只允许 `.stl` 上传
- 限制上传大小，默认 50 MB
- 上传文件保存到 `storage/uploads`
- 服务端生成文件名
- 不执行上传文件
- 不把上传文件提交进 git
- 不新增任何硬编码 token

当前仓库中的 `PrintGuard AI` Java 文件包含已暴露的 token 风险。第一期构建不应复用该文件；后续应单独移除或替换为环境变量方案。

## 15. Testing Plan

第一期至少包含：

- API health test
- create job API test
- STL upload validation test
- STL feature extraction unit test using a small fixture
- rule predictor unit test
- analyze endpoint integration test
- frontend basic render or typecheck

测试重点是链路可重复，而不是模型准确率。

## 16. Acceptance Criteria

第一期完成必须满足：

1. 本地后端可以启动。
2. 本地前端可以启动。
3. 用户可以从网页创建任务。
4. 用户可以上传 STL 文件。
5. 后端保存任务和文件元数据。
6. 后端提取基础 STL 几何特征。
7. 后端生成 `baseline-rules-v1` 风险预测。
8. 前端展示成功概率、三类风险、原因和建议。
9. 失败场景有可理解的错误反馈。
10. 自动化测试通过。
11. README 或开发文档说明本地启动方式。

## 17. Implementation Sequence

推荐实施顺序：

1. 建立 `services/ml` 包和规则预测单元测试。
2. 建立 `services/api` FastAPI 骨架、SQLite 模型和 API 测试。
3. 接入 STL 上传和本地存储。
4. 接入 STL 特征提取。
5. 接入分析接口和预测持久化。
6. 建立 `apps/web` Next.js 前端。
7. 接入前端表单、上传、分析和结果展示。
8. 补齐错误状态、开发文档和端到端手动验证。

## 18. Future Extension Points

第一期完成后，后续扩展顺序应是：

1. G-code 上传和 toolpath feature extraction
2. 标签提交和 dataset export
3. XGBoost/LightGBM baseline training
4. PostgreSQL 和 worker 队列
5. Three.js STL preview
6. Webcam frame upload and monitoring risk update

这些扩展不得改变第一期 file-first prediction 的核心产品表述。

## 19. Open Decisions Resolved for MVP

- Storage: SQLite plus local files for MVP.
- Model: rule-based baseline only.
- Geometry library: trimesh first, Open3D later.
- Worker: synchronous API path first, async worker later.
- UI: dashboard first, no landing page.
- Webcam: future module, not MVP.
- G-code: future phase, not first vertical demo.

## 20. Spec Review

This spec has no unresolved placeholder sections. It intentionally narrows the broader architecture into a first runnable product slice. It is consistent with the README and literature review direction: PrintGuard AI starts as a file-first FDM printability risk assessment system, with webcam monitoring and trained ML models deferred until the upload, feature extraction, prediction, and explanation loop is stable.
