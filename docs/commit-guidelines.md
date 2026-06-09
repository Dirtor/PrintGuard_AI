# Commit Message Guidelines

## 目标

建立一个自动化提交规范，保证仓库提交信息统一、清晰、可追溯，并方便后续使用自动化检查、CI 校验和变更日志生成。

## 1. 提交格式

每个提交信息由三部分组成：

1. 标题行
2. 空行
3. 可选正文

格式如下：

```text
<type>(<scope>): <subject>

<body>

<footer>
```

### 1.1 type

常用类型：

- `feat`：新增功能
- `fix`：修复 bug
- `docs`：文档变更
- `style`：代码格式、空格、分号、注释等不影响逻辑的改动
- `refactor`：代码重构，不改变功能
- `perf`：性能优化
- `test`：测试相关
- `build`：构建系统、依赖修改
- `ci`：CI/CD 配置变更
- `chore`：日常杂项维护
- `revert`：撤销之前的提交

### 1.2 scope

作用域可选，但建议写清楚改动模块，便于自动化统计。

示例：

- `feat(api): add prediction endpoint`
- `fix(ui): correct button style`
- `docs(ml): add training dataset guide`

### 1.3 subject

- 使用祈使句（imperative mood）
- 应该简短明确，不写成句子
- 不能以句号结尾
- 首字母小写

示例：

```text
feat: add dataset preparation script
fix(api): handle invalid file upload
docs: add commit message guidelines
```

## 2. 正文

正文可选。如果需要说明改动原因、背景、实现细节或设计权衡，请写在正文中。

正文要求：

- 使用完整句子
- 保持每行不超过 100 字符
- 在逻辑上分段描述

示例：

```text
feat(api): add prediction endpoint

Add a new /predict route to serve model inference requests. This endpoint accepts
uploaded STL metadata and returns a risk score with recommendations.
```

## 3. Footer

Footer 用于关联 issue、记录 BREAKING CHANGE、或注明合并信息。

示例：

```text
BREAKING CHANGE: update API response format

Closes #123
```

## 4. 示例

```text
feat(ml): add material classifier training script

Implement a KNN-based classifier for ABS/PLA material prediction. The script loads
raw dataset, preprocesses the features, and saves the trained model to
`data/processed/material_classifier.joblib`.

Closes #45
```

## 5. 校验规则

- 标题行必须存在，并符合 `<type>(<scope>): <subject>` 或 `<type>: <subject>` 格式
- `type` 必须是规范类型之一
- `subject` 不能超过 72 字符
- `body` 每行长度不超过 100 字符
- BREAKING CHANGE 必须写在 footer 中，并单独一行

## 6. 自动化执行建议

建议使用以下工具实现自动校验：

- `commitlint`：校验提交信息格式
- `husky`：在 `git commit` 时触发校验
- GitHub Actions：在 PR/Push 时自动检测提交信息

当前仓库已提供 `.commitlintrc.json` 和 GitHub Actions 校验工作流。

## 7. 规范摘要

- 统一使用 Conventional Commits 风格
- `type` 用于描述改动类型
- `scope` 用于描述改动模块
- `subject` 简明扼要
- `body` 说明原因与实现细节
- `footer` 记录 issue 和 BREAKING CHANGE
