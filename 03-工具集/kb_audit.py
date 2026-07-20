#!/usr/bin/env python3
"""知识库坏链/结构审计脚本。

用法：
    python kb_audit.py --kb-root /path/to/kb                    # 全量审计
    python kb_audit.py --kb-root /path/to/kb --check links      # 只检查链接
    python kb_audit.py --kb-root /path/to/kb --check structure  # 只检查结构
    python kb_audit.py --kb-root /path/to/kb --output report.md # 输出报告

检查维度：
    1. 坏链检查：所有 Markdown 文件中的相对链接是否有效
    2. 结构检查：目录结构是否符合规范
    3. frontmatter 检查：所有 .md 文件是否有完整的 frontmatter
    4. 术语冲突检查：同一概念是否使用不同名称（需配置术语表）
"""
import os
import sys
import re
import argparse
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict


def find_markdown_files(kb_root: str) -> List[Path]:
    """找到知识库中所有 .md 文件，排除指定目录。"""
    kb_path = Path(kb_root)
    exclude_dirs = {"_backup", ".git", ".obsidian", ".system", "__pycache__", "node_modules"}
    files = []
    for md_file in kb_path.rglob("*.md"):
        rel_path = md_file.relative_to(kb_path)
        if any(excl in rel_path.parts for excl in exclude_dirs):
            continue
        files.append(md_file)
    return sorted(files)


def extract_links(content: str) -> List[Tuple[str, str, int]]:
    """从 Markdown 内容中提取链接，返回 (链接文本, 链接URL, 行号)。"""
    links = []
    lines = content.split("\n")
    for i, line in enumerate(lines, 1):
        # 匹配 [text](url) 格式
        for match in re.finditer(r'\[([^\]]+)\]\(([^)]+)\)', line):
            links.append((match.group(1), match.group(2), i))
    return links


def check_links(kb_root: str) -> Dict:
    """检查所有 Markdown 文件中的相对链接是否有效。"""
    kb_path = Path(kb_root)
    files = find_markdown_files(kb_root)

    broken_links = defaultdict(list)  # {文件: [(链接文本, 链接URL, 行号)]}
    absolute_links = defaultdict(list)
    valid_count = 0
    total_count = 0

    for md_file in files:
        rel_path = md_file.relative_to(kb_path)
        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        links = extract_links(content)
        for text, url, line_no in links:
            total_count += 1

            # 跳过外部链接
            if url.startswith("http://") or url.startswith("https://"):
                valid_count += 1
                continue

            # 检查绝对路径
            if url.startswith("/"):
                absolute_links[str(rel_path)].append((text, url, line_no))
                continue

            # 解析相对路径
            # 去掉 anchor
            url_path = url.split("#")[0]
            if not url_path:
                valid_count += 1
                continue

            target_path = (md_file.parent / url_path).resolve()
            if target_path.exists():
                valid_count += 1
            else:
                broken_links[str(rel_path)].append((text, url, line_no))

    return {
        "total": total_count,
        "valid": valid_count,
        "broken": dict(broken_links),
        "absolute": dict(absolute_links),
    }


def check_structure(kb_root: str) -> Dict:
    """检查目录结构是否符合规范。"""
    kb_path = Path(kb_root)
    issues = []

    # 检查必需目录
    required_dirs = ["01-业务知识", "02-系统设计"]
    for dir_name in required_dirs:
        dir_path = kb_path / dir_name
        if not dir_path.exists():
            issues.append(f"缺少必需目录: {dir_name}")

    # 检查业务知识层模块
    business_dir = kb_path / "01-业务知识"
    if business_dir.exists():
        for module_dir in sorted(business_dir.iterdir()):
            if not module_dir.is_dir() or module_dir.name.startswith("_"):
                continue
            knowledge_file = module_dir / "KNOWLEDGE.md"
            if not knowledge_file.exists():
                # 检查是否为复杂模块（有子目录）
                subdirs = [d for d in module_dir.iterdir() if d.is_dir()]
                if not subdirs:
                    issues.append(f"业务知识模块缺少 KNOWLEDGE.md: {module_dir.name}")

    # 检查系统设计层模块
    design_dir = kb_path / "02-系统设计"
    if design_dir.exists():
        for domain_dir in sorted(design_dir.iterdir()):
            if not domain_dir.is_dir() or domain_dir.name.startswith("_"):
                continue
            for module_dir in sorted(domain_dir.iterdir()):
                if not module_dir.is_dir() or module_dir.name.startswith("_"):
                    continue
                # 检查 7 标准文件
                required_files = ["data-model.md", "state-machine.md", "field-rules.md"]
                for req_file in required_files:
                    if not (module_dir / req_file).exists():
                        issues.append(f"系统设计模块缺少 {req_file}: {domain_dir.name}/{module_dir.name}")

    return {"issues": issues}


def check_frontmatter(kb_root: str) -> Dict:
    """检查所有 .md 文件的 frontmatter 完整性。"""
    files = find_markdown_files(kb_root)
    required_fields = ["title", "description", "project", "doc_type", "module", "status", "date", "tags"]

    missing_frontmatter = []
    missing_fields = defaultdict(list)

    for md_file in files:
        rel_path = str(md_file.relative_to(kb_root))
        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        if not content.startswith("---\n"):
            missing_frontmatter.append(rel_path)
            continue

        end = content.find("\n---\n", 4)
        if end == -1:
            missing_frontmatter.append(rel_path)
            continue

        fm_text = content[4:end]
        fm_keys = set()
        for line in fm_text.split("\n"):
            if ":" in line and not line.startswith(" "):
                key = line.split(":")[0].strip()
                fm_keys.add(key)

        missing = [f for f in required_fields if f not in fm_keys]
        if missing:
            missing_fields[rel_path] = missing

    return {
        "missing_frontmatter": missing_frontmatter,
        "missing_fields": dict(missing_fields),
    }


def check_terminology(kb_root: str, term_map: Dict[str, List[str]]) -> Dict:
    """检查术语冲突。term_map: {标准术语: [变体1, 变体2, ...]}"""
    files = find_markdown_files(kb_root)
    conflicts = defaultdict(list)

    for md_file in files:
        rel_path = str(md_file.relative_to(kb_root))
        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        for standard, variants in term_map.items():
            for variant in variants:
                if variant in content:
                    # 找到具体行号
                    for i, line in enumerate(content.split("\n"), 1):
                        if variant in line:
                            conflicts[rel_path].append({
                                "line": i,
                                "variant": variant,
                                "standard": standard,
                                "context": line.strip()[:80],
                            })

    return {"conflicts": dict(conflicts)}


def print_report(kb_root: str, link_results: Dict, structure_results: Dict, fm_results: Dict, output_file: str = None):
    """打印审计报告。"""
    lines = []
    lines.append("# 知识库审计报告")
    lines.append(f"\n审计时间: {__import__('datetime').datetime.now().isoformat()}")
    lines.append(f"知识库路径: {kb_root}")

    # 链接检查
    lines.append("\n## 链接检查")
    lines.append(f"- 总链接数: {link_results['total']}")
    lines.append(f"- 有效链接: {link_results['valid']}")
    lines.append(f"- 坏链文件数: {len(link_results['broken'])}")
    lines.append(f"- 绝对路径链接文件数: {len(link_results['absolute'])}")

    if link_results["broken"]:
        lines.append("\n### 坏链清单")
        for file, links in sorted(link_results["broken"].items()):
            lines.append(f"\n**{file}**")
            for text, url, line_no in links:
                lines.append(f"- L{line_no}: [{text}]({url})")

    if link_results["absolute"]:
        lines.append("\n### 绝对路径链接（建议改为相对路径）")
        for file, links in sorted(link_results["absolute"].items()):
            lines.append(f"\n**{file}**")
            for text, url, line_no in links:
                lines.append(f"- L{line_no}: [{text}]({url})")

    # 结构检查
    lines.append("\n## 结构检查")
    if structure_results["issues"]:
        for issue in structure_results["issues"]:
            lines.append(f"- ⚠️ {issue}")
    else:
        lines.append("✅ 结构检查通过")

    # frontmatter 检查
    lines.append("\n## Frontmatter 检查")
    lines.append(f"- 缺少 frontmatter 的文件: {len(fm_results['missing_frontmatter'])}")
    lines.append(f"- 字段缺失的文件: {len(fm_results['missing_fields'])}")

    if fm_results["missing_frontmatter"]:
        lines.append("\n### 缺少 frontmatter 的文件")
        for f in fm_results["missing_frontmatter"][:10]:
            lines.append(f"- {f}")
        if len(fm_results["missing_frontmatter"]) > 10:
            lines.append(f"- ... 还有 {len(fm_results['missing_frontmatter']) - 10} 个")

    if fm_results["missing_fields"]:
        lines.append("\n### 字段缺失的文件")
        for file, fields in sorted(fm_results["missing_fields"].items())[:10]:
            lines.append(f"- {file}: 缺少 {', '.join(fields)}")
        if len(fm_results["missing_fields"]) > 10:
            lines.append(f"- ... 还有 {len(fm_results['missing_fields']) - 10} 个")

    report = "\n".join(lines)

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已保存到: {output_file}")
    else:
        print(report)


def main():
    parser = argparse.ArgumentParser(description="知识库审计脚本")
    parser.add_argument("--kb-root", default=".", help="知识库根目录")
    parser.add_argument("--check", choices=["links", "structure", "frontmatter", "all"], default="all", help="检查类型")
    parser.add_argument("--output", help="输出报告文件路径")
    args = parser.parse_args()

    kb_root = os.path.abspath(args.kb_root)
    if not os.path.exists(kb_root):
        print(f"❌ 知识库根目录不存在: {kb_root}")
        sys.exit(1)

    link_results = {"total": 0, "valid": 0, "broken": {}, "absolute": {}}
    structure_results = {"issues": []}
    fm_results = {"missing_frontmatter": [], "missing_fields": {}}

    if args.check in ["links", "all"]:
        print("检查链接...")
        link_results = check_links(kb_root)

    if args.check in ["structure", "all"]:
        print("检查结构...")
        structure_results = check_structure(kb_root)

    if args.check in ["frontmatter", "all"]:
        print("检查 frontmatter...")
        fm_results = check_frontmatter(kb_root)

    print_report(kb_root, link_results, structure_results, fm_results, args.output)

    # 退出码
    has_issues = (
        len(link_results["broken"]) > 0
        or len(structure_results["issues"]) > 0
        or len(fm_results["missing_frontmatter"]) > 0
    )
    sys.exit(1 if has_issues else 0)


if __name__ == "__main__":
    main()
