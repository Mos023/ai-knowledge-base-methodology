#!/usr/bin/env python3
"""Frontmatter 批量修复脚本：为知识库中缺少 frontmatter 或字段缺失的文件自动补齐。

用法：
    python kb_frontmatter_repair.py --kb-root /path/to/kb --dry-run   # 预览
    python kb_frontmatter_repair.py --kb-root /path/to/kb --apply     # 执行修复

功能：
    1. 扫描所有 .md 文件，检查 frontmatter 是否存在
    2. 缺少 frontmatter 的文件：根据路径推断 module/doc_type，生成 frontmatter
    3. frontmatter 字段缺失的文件：补齐缺失字段
    4. 支持 dry-run 预览，不实际修改文件
"""
import os
import sys
import re
import argparse
from datetime import date
from pathlib import Path
from typing import Dict, Optional

REQUIRED_FIELDS = ["title", "description", "project", "doc_type", "module", "status", "date", "tags"]

# 路径到模块的映射规则
MODULE_PATTERNS = [
    (r"01-业务知识/(\d+)-([^/]+)", "business"),
    (r"02-系统设计/[^/]+/(\d+)-([^/]+)", "design"),
    (r"03-场景库/(\d+)-([^/]+)", "business"),
    (r"05-过程文档/([^/]+)", "process"),
]


def infer_module_from_path(filepath: str, kb_root: str) -> tuple:
    """从文件路径推断模块名和文档类型。"""
    rel_path = os.path.relpath(filepath, kb_root)

    for pattern, doc_type in MODULE_PATTERNS:
        match = re.search(pattern, rel_path)
        if match:
            if doc_type == "process":
                return match.group(1), doc_type
            else:
                return match.group(2), doc_type

    # 默认处理
    dirname = os.path.basename(os.path.dirname(filepath))
    return dirname, "reference"


def infer_doc_type(filepath: str, content: str) -> str:
    """根据文件内容和路径推断文档类型。"""
    basename = os.path.basename(filepath).lower()

    if "tutorial" in basename or "指南" in basename or "快速开始" in basename:
        return "tutorial"
    if "how-to" in basename or "如何" in basename or "步骤" in basename:
        return "how-to"
    if "reference" in basename or "api" in basename or "字段" in basename:
        return "reference"
    if "explanation" in basename or "说明" in basename or "背景" in basename:
        return "explanation"

    # 根据内容判断
    if re.search(r'步骤\s*\d+[:：]|Step\s+\d+[:：]', content):
        return "how-to"
    if re.search(r'\|.*\|.*\|', content) and len(content) < 5000:
        return "reference"

    return "reference"


def parse_frontmatter(content: str) -> Optional[Dict]:
    """提取 YAML frontmatter。"""
    if not content.startswith("---\n"):
        return None
    end = content.find("\n---\n", 4)
    if end == -1:
        return None
    fm_text = content[4:end]
    result = {}
    current_key = None
    for line in fm_text.split("\n"):
        if line.startswith("  - ") or line.startswith("- "):
            # 列表项
            if current_key:
                if current_key not in result:
                    result[current_key] = []
                result[current_key].append(line.strip().lstrip("- "))
        elif ":" in line:
            key, value = line.split(":", 1)
            current_key = key.strip()
            value = value.strip().strip('"').strip("'")
            if value:
                result[current_key] = value
    return result


def format_frontmatter(fm: Dict) -> str:
    """格式化 frontmatter 为 YAML 字符串。"""
    lines = ["---"]
    for key, value in fm.items():
        if isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {item}")
        else:
            lines.append(f'{key}: "{value}"')
    lines.append("---")
    return "\n".join(lines)


def repair_file(filepath: str, kb_root: str, dry_run: bool = True) -> Dict:
    """修复单个文件的 frontmatter。"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    rel_path = os.path.relpath(filepath, kb_root)
    result = {
        "file": rel_path,
        "action": "none",
        "missing_fields": [],
        "added_fields": [],
    }

    fm = parse_frontmatter(content)
    module_name, inferred_type = infer_module_from_path(filepath, kb_root)

    if fm is None:
        # 完全缺少 frontmatter
        title = os.path.splitext(os.path.basename(filepath))[0]
        doc_type = infer_doc_type(filepath, content)
        new_fm = {
            "title": title,
            "description": f"{module_name}模块{doc_type}文档",
            "project": "my-project",
            "doc_type": doc_type,
            "module": module_name,
            "status": "草稿",
            "date": date.today().isoformat(),
            "tags": [module_name],
        }
        result["action"] = "add_frontmatter"
        result["added_fields"] = list(new_fm.keys())

        if not dry_run:
            new_content = format_frontmatter(new_fm) + "\n\n" + content
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_content)
    else:
        # 检查缺失字段
        missing = [f for f in REQUIRED_FIELDS if f not in fm]
        if missing:
            result["action"] = "repair_fields"
            result["missing_fields"] = missing

            # 补齐缺失字段
            if "title" in missing:
                fm["title"] = os.path.splitext(os.path.basename(filepath))[0]
            if "description" in missing:
                fm["description"] = f"{module_name}模块文档"
            if "project" in missing:
                fm["project"] = "my-project"
            if "doc_type" in missing:
                fm["doc_type"] = infer_doc_type(filepath, content)
            if "module" in missing:
                fm["module"] = module_name
            if "status" in missing:
                fm["status"] = "草稿"
            if "date" in missing:
                fm["date"] = date.today().isoformat()
            if "tags" in missing:
                fm["tags"] = [module_name]

            result["added_fields"] = missing

            if not dry_run:
                # 替换 frontmatter
                end = content.find("\n---\n", 4)
                if end != -1:
                    body = content[end + 5:]
                    new_content = format_frontmatter(fm) + "\n" + body
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(new_content)

    return result


def scan_and_repair(kb_root: str, dry_run: bool = True) -> list:
    """扫描并修复知识库中所有 .md 文件。"""
    results = []
    kb_path = Path(kb_root)

    for md_file in kb_path.rglob("*.md"):
        # 跳过排除目录
        rel_path = str(md_file.relative_to(kb_path))
        if any(skip in rel_path for skip in ["_backup/", ".git/", ".obsidian/", ".system/", "__pycache__"]):
            continue

        result = repair_file(str(md_file), kb_root, dry_run)
        if result["action"] != "none":
            results.append(result)

    return results


def main():
    parser = argparse.ArgumentParser(description="批量修复知识库 frontmatter")
    parser.add_argument("--kb-root", default=".", help="知识库根目录")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际修改")
    parser.add_argument("--apply", action="store_true", help="执行修复")
    args = parser.parse_args()

    if not args.dry_run and not args.apply:
        print("请指定 --dry-run 或 --apply")
        sys.exit(1)

    kb_root = os.path.abspath(args.kb_root)
    dry_run = args.dry_run

    print(f"{'[DRY-RUN] ' if dry_run else ''}扫描知识库: {kb_root}")
    results = scan_and_repair(kb_root, dry_run)

    if not results:
        print("✅ 所有文件的 frontmatter 完整，无需修复")
        return

    print(f"\n发现 {len(results)} 个文件需要修复:\n")

    add_count = sum(1 for r in results if r["action"] == "add_frontmatter")
    repair_count = sum(1 for r in results if r["action"] == "repair_fields")

    print(f"  缺少 frontmatter: {add_count} 个文件")
    print(f"  字段缺失: {repair_count} 个文件")
    print()

    for r in results[:20]:
        action_icon = "🆕" if r["action"] == "add_frontmatter" else "🔧"
        print(f"  {action_icon} {r['file']}")
        if r["action"] == "repair_fields":
            print(f"     缺失字段: {', '.join(r['missing_fields'])}")

    if len(results) > 20:
        print(f"\n  ... 还有 {len(results) - 20} 个文件")

    if dry_run:
        print(f"\n[DRY-RUN] 预览完成。使用 --apply 执行修复。")
    else:
        print(f"\n✅ 修复完成。")


if __name__ == "__main__":
    main()
