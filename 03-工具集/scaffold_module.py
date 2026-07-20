#!/usr/bin/env python3
"""脚手架脚本：基于空白模板为新模块创建系统设计文档骨架。

用法：
    python scaffold_module.py --module "01-用户管理" --domain "my-platform"
    python scaffold_module.py --module "02-订单管理" --domain "my-platform" --kb-root /path/to/kb

生成的目录结构：
    02-系统设计/{domain}/{module}/
    ├── data-model.md
    ├── state-machine.md
    ├── page-design.md
    ├── interaction-design.md
    ├── permission-matrix.md
    ├── field-rules.md
    └── api-design.md

所有文件都从模板复制，模块名占位符自动替换。
"""
import os
import sys
import argparse
from datetime import date

TEMPLATE_FILES = [
    "data-model.md",
    "state-machine.md",
    "page-design.md",
    "interaction-design.md",
    "permission-matrix.md",
    "field-rules.md",
    "api-design.md",
]

DOC_NUMBER_PATTERNS = {
    "data-model.md":         "数据模型",
    "state-machine.md":      "状态机",
    "page-design.md":        "页面设计",
    "interaction-design.md": "交互设计",
    "permission-matrix.md":  "权限矩阵",
    "field-rules.md":        "字段规则",
    "api-design.md":         "API设计",
}


def extract_module_name(dirname: str) -> str:
    """从目录名提取中文模块名，如 '01-用户管理' -> '用户管理'"""
    parts = dirname.split("-", 1)
    if len(parts) == 2:
        return parts[1]
    return dirname


def get_template_dir(kb_root: str) -> str:
    """获取模板目录，优先使用知识库本地的模板，否则使用脚本自带的模板。"""
    local_templates = os.path.join(kb_root, "04-规范模板", "templates")
    if os.path.exists(local_templates):
        return local_templates
    # 回退到脚本自带的模板目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, "templates")


def scaffold_module(module_dirname: str, domain: str, kb_root: str) -> bool:
    """为指定模块创建完整的系统设计文档骨架。"""
    module_name = extract_module_name(module_dirname)
    target_base = os.path.join(kb_root, "02-系统设计", domain)
    target_dir = os.path.join(target_base, module_dirname)
    templates_dir = get_template_dir(kb_root)

    if not os.path.exists(templates_dir):
        print(f"❌ 模板目录不存在: {templates_dir}")
        print("   请先创建模板目录或指定正确的知识库根目录")
        return False

    # 检查是否已存在
    if os.path.exists(target_dir):
        existing = os.listdir(target_dir)
        if existing:
            print(f"⚠️  目录已存在且有内容: {target_dir}")
            print(f"   已有文件: {', '.join(existing)}")
            resp = input("   是否覆盖？(y/N): ").strip().lower()
            if resp != "y":
                print("   已跳过。")
                return False

    os.makedirs(target_dir, exist_ok=True)
    today = date.today().isoformat()

    created = []
    for template_file in TEMPLATE_FILES:
        template_path = os.path.join(templates_dir, template_file)
        target_path = os.path.join(target_dir, template_file)

        if not os.path.exists(template_path):
            print(f"⚠️  模板不存在，跳过: {template_file}")
            continue

        with open(template_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 替换占位符
        content = content.replace("{{MODULE_NAME}}", module_name)
        content = content.replace("{{MODULE_DIR}}", module_dirname)
        content = content.replace("{{DATE}}", today)
        content = content.replace("{{DOMAIN}}", domain)

        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)

        created.append(template_file)

    print(f"✅ 已创建模块: {module_dirname}")
    print(f"   目录: {target_dir}")
    print(f"   文件: {', '.join(created)}")
    print(f"\n下一步：")
    print(f"   1. 编辑 {target_dir}/data-model.md 定义数据模型")
    print(f"   2. 编辑 {target_dir}/state-machine.md 定义状态机")
    print(f"   3. 运行 python check_modules.py --module \"{module_dirname}\" 检查完整性")
    return True


def main():
    parser = argparse.ArgumentParser(description="为新模块创建系统设计文档骨架")
    parser.add_argument("--module", required=True, help="模块目录名，如 '01-用户管理'")
    parser.add_argument("--domain", required=True, help="业务域名称，如 'my-platform'")
    parser.add_argument("--kb-root", default=".", help="知识库根目录（默认当前目录）")
    args = parser.parse_args()

    kb_root = os.path.abspath(args.kb_root)
    if not os.path.exists(kb_root):
        print(f"❌ 知识库根目录不存在: {kb_root}")
        sys.exit(1)

    success = scaffold_module(args.module, args.domain, kb_root)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
