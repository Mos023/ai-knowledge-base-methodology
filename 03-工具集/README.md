# 工具集使用说明

本目录包含知识库管理的三个核心工具脚本，均为独立可运行的 Python 脚本，无外部依赖。

## 工具清单

| 工具 | 用途 | 使用频率 |
|------|------|---------|
| `scaffold_module.py` | 为新模块创建 7 标准文件骨架 | 每次新增模块 |
| `check_modules.py` | 扫描模块完整度，输出质量报告 | 每周/每次合并后 |
| `kb_frontmatter_repair.py` | 批量修复 frontmatter 缺失或字段不全 | 合并后/定期维护 |
| `kb_audit.py` | 全库坏链/结构/frontmatter 审计 | 每月/每次大变更后 |

## 快速开始

```bash
# 1. 创建新模块
python scaffold_module.py --module "01-用户管理" --domain "my-platform" --kb-root /path/to/kb

# 2. 检查模块完整度
python check_modules.py --kb-root /path/to/kb --domain "my-platform"

# 3. 修复 frontmatter
python kb_frontmatter_repair.py --kb-root /path/to/kb --dry-run
python kb_frontmatter_repair.py --kb-root /path/to/kb --apply

# 4. 全库审计
python kb_audit.py --kb-root /path/to/kb --output audit-report.md
```

## 详细用法

### scaffold_module.py

为新模块创建系统设计文档骨架。

```bash
python scaffold_module.py \
    --module "01-用户管理" \      # 模块目录名（必需）
    --domain "my-platform" \       # 业务域名称（必需）
    --kb-root /path/to/kb          # 知识库根目录（默认当前目录）
```

生成的目录结构：
```
02-系统设计/my-platform/01-用户管理/
├── data-model.md          # 数据模型
├── state-machine.md       # 状态机
├── page-design.md         # 页面设计
├── interaction-design.md  # 交互设计
├── permission-matrix.md   # 权限矩阵
├── field-rules.md         # 字段规则
└── api-design.md          # API设计
```

### check_modules.py

扫描模块完整度，输出质量报告。

```bash
# 检查所有模块
python check_modules.py --kb-root /path/to/kb --domain "my-platform"

# 检查指定模块
python check_modules.py --kb-root /path/to/kb --domain "my-platform" --module "01-用户管理"

# JSON 格式输出（用于 CI）
python check_modules.py --kb-root /path/to/kb --domain "my-platform" --json

# 显示详细链接问题
python check_modules.py --kb-root /path/to/kb --domain "my-platform" --verbose
```

检查维度：
1. 必需文档是否存在（7 标准文件）
2. Frontmatter 是否完整
3. 关联文档引用是否存在
4. 是否有【待补充】标记

### kb_frontmatter_repair.py

批量修复 frontmatter。

```bash
# 预览模式（不实际修改）
python kb_frontmatter_repair.py --kb-root /path/to/kb --dry-run

# 执行修复
python kb_frontmatter_repair.py --kb-root /path/to/kb --apply
```

功能：
- 缺少 frontmatter 的文件：根据路径推断 module/doc_type，生成 frontmatter
- frontmatter 字段缺失的文件：补齐缺失字段

### kb_audit.py

全库审计。

```bash
# 全量审计
python kb_audit.py --kb-root /path/to/kb

# 只检查链接
python kb_audit.py --kb-root /path/to/kb --check links

# 只检查结构
python kb_audit.py --kb-root /path/to/kb --check structure

# 只检查 frontmatter
python kb_audit.py --kb-root /path/to/kb --check frontmatter

# 输出报告到文件
python kb_audit.py --kb-root /path/to/kb --output audit-report.md
```

检查维度：
1. 坏链检查：所有相对链接是否有效
2. 结构检查：目录结构是否符合规范
3. frontmatter 检查：所有 .md 文件是否有完整的 frontmatter

## 在 CI/CD 中使用

```yaml
# .github/workflows/kb-audit.yml
name: Knowledge Base Audit
on: [push, pull_request]

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Run audit
        run: |
          python 03-工具集/kb_audit.py --kb-root . --output audit-report.md
      - name: Upload report
        uses: actions/upload-artifact@v3
        with:
          name: audit-report
          path: audit-report.md
```

## 自定义配置

### 修改必需文档清单

编辑 `check_modules.py`：

```python
REQUIRED_DOCS = [
    "data-model.md",
    "state-machine.md",
    "page-design.md",
    "interaction-design.md",
    "permission-matrix.md",
    "field-rules.md",
    # 添加你的自定义文档
    "custom-doc.md",
]
```

### 修改 frontmatter 必填字段

编辑 `kb_frontmatter_repair.py`：

```python
REQUIRED_FIELDS = [
    "title", "description", "project", "doc_type",
    "module", "status", "date", "tags",
    # 添加你的自定义字段
    "author", "version",
]
```

### 添加术语冲突检查

编辑 `kb_audit.py`，在 `main()` 中添加：

```python
TERM_MAP = {
    "采购方案": ["采购预案", "采购计划"],
    "集中会审": ["会审", "集中审批"],
}

# 在 check_all 中添加术语检查
term_results = check_terminology(kb_root, TERM_MAP)
```

## 注意事项

1. **备份**：执行 `--apply` 前务必备份知识库
2. **编码**：所有脚本假设文件为 UTF-8 编码
3. **路径**：脚本中的路径分隔符已处理 Windows/Unix 兼容
4. **排除目录**：`_backup/`、`.git/`、`.obsidian/`、`.system/`、`__pycache__/` 自动排除
