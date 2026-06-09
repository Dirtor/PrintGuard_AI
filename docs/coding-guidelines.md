# PrintGuard AI Coding Guidelines

## 1. 总体原则

- 代码应以“可读性第一、可维护性第二”为核心目标。
- 每个文件和函数只承担单一职责。
- 每次改动应尽量让代码易于理解，而不是短小巧妙。
- 避免隐式行为，优先显式接口和清晰数据流。
- 先写测试，再改动核心业务逻辑。

## 2. 代码风格

### 2.1 统一格式

- Python：使用 `black` 和 `isort`。
- JS/TS：使用 `Prettier` 和 `ESLint`。
- 统一使用工具格式化，而不是人工对齐。
- 由工具决定样式，开发者聚焦在逻辑。

### 2.2 命名

- Python 变量/函数：`snake_case`
- Python 类名：`PascalCase`
- JS/TS 变量/函数：`camelCase`
- JS/TS 类名：`PascalCase`
- 常量：`UPPER_SNAKE_CASE`
- 文件名：Python 使用 `snake_case.py`，前端使用 `kebab-case.tsx` / `kebab-case.js`

### 2.3 代码结构

- 函数应保持短小且职责单一。
- 复杂逻辑拆成多个可复用函数。
- 每个模块只处理一类功能，避免“巨型脚本”。
- 先看接口，再看实现。

## 3. Python 规范

### 3.1 风格

- 遵循 PEP 8。
- 每行长度建议 `100` 字符以内。
- 顶层模块应包含简要 docstring。
- 函数和类使用 Google 风格 docstring。

### 3.2 类型

- 尽量使用 Python 类型注解。
- 复杂数据结构使用 `TypedDict` 或 `dataclass`。
- 输入输出类型清晰可见。

### 3.3 导入

- 导入顺序：标准库 → 第三方库 → 项目内部库。
- 使用 `isort` 自动排序。
- 避免 `from module import *`。

### 3.4 异常处理

- 捕获具体异常，不要使用裸 `except:`。
- 不要吞掉异常信息。
- 错误提示要尽可能说明“什么出错”和“为什么出错”。

### 3.5 测试

- 使用 `pytest`。
- 每个模块至少一个测试文件。
- 覆盖核心业务逻辑和边界情况。

## 4. JS/TS 规范

### 4.1 代码风格

- 统一使用 `const` / `let`。
- 优先 `const`。
- 使用 `Prettier` 自动格式化。
- 项目规则统一，不要个人定制样式。

### 4.2 类型

- TypeScript 应充分使用 `type` 或 `interface`。
- 避免 `any`。
- 组件 props 和 API 数据结构要明确类型。

### 4.3 React/Next

- 组件使用 `PascalCase` 命名。
- 组件尽量保持粒度小。
- 避免过度嵌套逻辑。
- 状态管理优先简单、自上而下传递。

### 4.4 依赖管理

- 只安装必要依赖。
- `package.json` 中记录真实依赖。
- 提交锁文件：`package-lock.json` 或 `pnpm-lock.yaml`。

## 5. 项目结构与模块划分

- `apps/web/`：前端应用。
- `services/api/`：后端接口。
- `services/worker/`：后台任务处理。
- `services/ml/`：机器学习训练、特征、推理。
- `data/`：原始和处理后数据集。
- `storage/`：运行时存储文件。

## 6. 注释和文档

- 只在必要时写注释。
- 注释应解释“为什么”而不是“做了什么”。
- `TODO` / `FIXME` 仅用于真实待办。
- 关键流程和运行方法应写入 `README` 或 `docs/`。

## 7. Git 与协作

- Commit 使用规范前缀：`feat:`, `fix:`, `chore:`, `docs:`。
- 提交信息描述改动目标，不写流水账。
- 分支应小而专注，频繁提交。
- PR 说明应包含“改了什么、为什么改、如何验证”。

## 8. 代码质量保障

- 关键改动前后运行自动格式化和静态检查：
  - Python：`black`, `isort`, `pytest`
  - JS/TS：`prettier`, `eslint`
- 重要业务逻辑应有测试覆盖。
- 依赖改变时检查是否需要同步文档。

## 9. 工具推荐

- Python：`black`, `isort`, `flake8`, `pytest`
- JS/TS：`prettier`, `eslint`, `typescript`
- Git：`git status`, `git diff`, `git commit -m`, `git push`

## 10. 关键落地规则

1. 统一用工具格式化，避免个人风格差异。
2. 命名要语义化，避免缩写和魔法数字。
3. 逻辑要分层，UI 层不直接写业务算法。
4. 所有重要改动应可复现并通过自动化检查。
