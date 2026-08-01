# PrintGuard AI 开发计划

## 1. 目标

构建一个可运行的 PrintGuard AI 预测平台，包含：
- STL / G-code / 切片参数分析
- 多模态失败风险预测
- FastAPI 后端 + Celery worker + Next.js 前端
- 基本数据存储与作业状态管理
- 失败类型风险与优化建议输出

## 2. 当前发现

- 核心目录结构已搭建，但大部分接口与 ML 模块仍为 placeholder。
- `docker-compose.yml` 已定义 api、worker、redis、web 服务。
- 项目缺少依赖清单文件（`requirements.txt` / `pyproject.toml` / `package.json`）。
- 当前 Git 拉取失败：远程仓库访问超时。

## 3. 开发阶段

### 阶段 1：环境与基础设施

1. 确认依赖清单
   - 补齐 Python 依赖文件：`requirements.txt` 或 `pyproject.toml`
   - 补齐前端依赖文件：`apps/web/package.json`
2. 验证 Docker Compose 启动流程
   - `docker-compose up --build`
   - 检查 `api`、`worker`、`redis`、`web` 是否可启动
3. 设定本地目录结构
   - `data/`、`storage/` 读写权限
   - `printguard-ai/services/api/app/core/config.py` 中的配置参数

### 阶段 2：后端与任务流程

1. 实现文件上传接口
   - `POST /upload/` 接收 STL、G-code、Webcam 图像等
   - 存储上传文件至 `storage/` 或 `data/`
2. 实现作业状态接口
   - `GET /jobs/` 返回当前任务状态
   - 作业状态包括：pending、running、completed、failed
3. 实现预测接口
   - `POST /predict/` 调度任务或直接执行预测
   - 返回风险评分、失败类型、关键原因、建议
4. 实现 Webcam 接口
   - `POST /webcam/` 接收实时图像
   - 支持实时更新预测或保存帧数据
5. 将 API 与 Celery worker 连接
   - 后端通过 Celery 任务发送特征提取和预测请求
   - `services/worker/tasks` 中放置任务实现

### 阶段 3：特征提取与模型

1. 实现特征提取逻辑
   - `services/ml/features/geometry.py`：STL 几何特征
   - `services/ml/features/gcode.py`：G-code 特征
   - `services/ml/features/slicer_params.py`：切片参数特征
   - `services/ml/features/webcam.py`：图像 / 视频特征
2. 定义失败类型与标签
   - 主要失败类型：首层失败、层移、支撑坍塌
   - 建立失败原因分类标准
3. 完成基线模型逻辑
   - `baseline_xgboost.py` 作为第一版预测模型
   - `vision_cnn.py` 作为视觉分析候选模型
4. 实现推理流程
   - `services/ml/inference/predictor.py` 返回可解释结果
   - `services/ml/inference/explainer.py` 生成失败原因与建议
5. 数据集方案执行
   - 根据 `docs/dataset-plan.md` 设计数据收集方案
   - 做出训练/验证/测试拆分策略

### 阶段 4：前端与用户体验

1. 实现文件上传界面
   - 支持 STL/G-code 上传
   - 显示上传进度和任务状态
2. 结果展示页面
   - 风险评分、失败类型、原因说明、优化建议
   - 显示当前任务状态和作业历史
3. 可视化展示
   - 3D 模型预览（如 Three.js）
   - Webcam 监控/实时帧展示
4. 交互优化
   - 清晰的错误提示
   - 可重试预测的按钮
   - 对新用户友好的引导文本

### 阶段 5：测试与文档

1. 编写后端测试
   - API 测试覆盖上传、预测、作业查询、Webcam
2. 编写模型与任务测试
   - 特征提取、推理输出、Celery 任务状态
3. 编写前端测试（如可行）
   - UI 基本交互测试
4. 补全项目文档
   - `README.md`
   - `docs/architecture.md`
   - `docs/api.md`
   - `docs/dataset-plan.md`
   - `docs/development-plan.md`

## 4. 优先级任务清单

### 立即优先
- 创建或补全项目依赖清单
- 让 Docker Compose 能够正常启动项目
- 完成上传接口与预测接口的基本占位逻辑
- 让 Celery worker 可连接并运行

### 中期优先
- 实现关键特征提取模块
- 让 `POST /predict/` 返回真实风险预测结果
- 完善 `GET /jobs/` 的任务状态管理
- 设计和实现最小训练数据流程

### 长期优先
- 增加 Explainable AI 输出
- 完成前端预测结果展示与 3D 可视化
- 实现 Webcam 实时分析
- 将初版 MVP 变成稳定可演示产品

## 5. 交付里程碑

1. MVP 版本：可上传 STL，后端可进行基础预测并返回风险评分。
2. 扩展版本：支持 G-code / 切片参数分析，完成 Celery 作业调度。
3. 视觉增强：支持 webcam 上传与实时推理。
4. 完整演示：前端可展示结果，含失败类型和优化建议。

---

> 备注：如果你希望，我可以继续补充为 `printguard-ai/README.md` 添加开发指南链接，或直接生成任务卡片。