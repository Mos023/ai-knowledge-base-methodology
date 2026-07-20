#!/usr/bin/env python3
"""质量检查脚本：扫描所有模块的系统设计文档，输出完整度报告。

用法：
    python check_modules.py --kb-root /path/to/kb              # 检查所有模块
    python check_modules.py --kb-root /path/to/kb --json       # JSON 格式输出
    python check_modules.py --kb-root /path/to/kb --module "01-用户管理"  # 检查指定模块

检查维度：
    1. 必需文档是否存在（data-model, state-machine, page-design,
       interaction-design, permission-matrix, field-rules, api-design）
    2. Frontmatter 是否完整（必填字段是否缺失）
    3. 关联文档引用是否存在（是否指向不存在的文件）
    4. 是否有【待补充】标记
"""
import os
import sys
import json
import re
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REQUIRED_DOCS = [
    "data-model.md",
    "state-machine.md",
    "page-design.md",
    "interaction-design.md",
    "permission-matrix.md",
    "field-rules.md",
]

OPTIONAL_DOCS = [
    "api-design.md",
]

REQUIRED_FRONTMATTER = [
    "title",
    "description",
    "project",
    "doc_type",
    "module",
    "status",
    "date",
    "tags",
]


def parse_frontmatter(content: str) -> Optional[Dict]:
    """提取 YAML frontmatter。"""
    if not content.startswith("---\n"):
        return None
    end = content.find("\n---\n", 4)
    if end == -1:
        return None
    fm_text = content[4:end]
    result = {}
    for line in fm_text.split("\n"):
        if ":" in line:
            key, value = line.split(":", 1)
            result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def check_module(module_path: str, module_name: str) -> Dict:
    """检查单个模块的完整度。"""
    result = {
        "module": module_name,
        "path": module_path,
        "missing_docs": [],
        "stub_docs": [],
        "frontmatter_issues": [],
        "pending_marks": [],
        "link_issues": [],
        "score": 0,
    }

    all_docs = REQUIRED_DOCS + OPTIONAL_DOCS
    existing_docs = [f for f in os.listdir(module_path) if f.endswith(".md")]

    # 检查缺失文档
    for doc in REQUIRED_DOCS:
        if doc not in existing_docs:
            result["missing_docs"].append(doc)

    # 检查每个现有文档
    for doc in existing_docs:
        doc_path = os.path.join(module_path, doc)
        with open(doc_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 检查是否为 stub（去掉 frontmatter 后不足 100 字符）
        fm = parse_frontmatter(content)
        body = content
        if fm:
            end = content.find("\n---\n", 4)
            if end != -1:
                body = content[end + 5:]

        body_clean = re.sub(r'\s+', '', body)
        if len(body_clean) < 100:
            result["stub_docs"].append(doc)

        # 检查 frontmatter
        if not fm:
            result["frontmatter_issues"].append(f"{doc}: 缺少 frontmatter")
        else:
            missing_fm = [k for k in REQUIRED_FRONTMATTER if k not in fm]
            if missing_fm:
                result["frontmatter_issues"].append(f"{doc}: 缺少字段 {', '.join(missing_fm)}")

        # 检查【待补充】标记
        pending_count = len(re.findall(r'【待补充】|【待确认】|TODO|FIXME', content))
        if pending_count > 0:
            result["pending_marks"].append(f"{doc}: {pending_count} 处待补充")

        # 检查相对链接
        links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
        for link_text, link_url in links:
            if link_url.startswith("http"):
                continue
            if link_url.startswith("/"):
                result["link_issues"].append(f"{doc}: 绝对路径链接 {link_url}")
                continue
            # 解析相对路径
            link_path = os.path.normpath(os.path.join(module_path, link_url))
            if not os.path.exists(link_path):
                result["link_issues"].append(f"{doc}: 坏链 {link_url}")

    # 计算得分
    total_checks = len(REQUIRED_DOCS) + 1  # 文档数 + frontmatter
    passed = len(REQUIRED_DOCS) - len(result["missing_docs"])
    if not result["frontmatter_issues"]:
        passed += 1
    result["score"] = round(passed / total_checks * 100)

    return result


def scan_all_modules(kb_root: str, domain: str) -> List[Dict]:
    """扫描指定域下的所有模块。"""
    target_base = os.path.join(kb_root, "02-系统设计", domain)
    if not os.path.exists(target_base):
        return []

    results = []
    for item in sorted(os.listdir(target_base)):
        item_path = os.path.join(target_base, item)
        if os.path.isdir(item_path) and not item.startswith("_"):
            result = check_module(item_path, item)
            results.append(result)
    return results


def print_report(results: List[Dict], verbose: bool = False):
    """打印人类可读的报告。"""
    total = len(results)
    complete = sum(1 for r in results if r["score"] == 100)
    has_issues = sum(1 for r in results if r["missing_docs"] or r["frontmatter_issues"])

    print(f"\n{'='*60}")
    print(f"知识库模块完整度报告")
    print(f"{'='*60}")
    print(f"总模块数: {total}")
    print(f"完整模块: {complete} ({complete/total*100:.0f}%)" if total > 0 else "完整模块: 0")
    print(f"有问题模块: {has_issues}")
    print(f"{'='*60}\n")

    for r in results:
        status = "✅" if r["score"] == 100 else "⚠️" if r["score"] >= 70 else "❌"
        print(f"{status} {r['module']} (得分: {r['score']}%)")

        if r["missing_docs"]:
            print(f"   缺失文档: {', '.join(r['missing_docs'])}")
        if r["stub_docs"]:
            print(f"   空文档: {', '.join(r['stub_docs'])}")
        if r["frontmatter_issues"]:
            for issue in r["frontmatter_issues"][:3]:
                print(f"   frontmatter: {issue}")
            if len(r["frontmatter_issues"]) > 3:
                print(f"   ... 还有 {len(r['frontmatter_issues'])-3} 个问题")
        if r["pending_marks"]:
            for mark in r["pending_marks"]:
                print(f"   待补充: {mark}")
        if verbose and r["link_issues"]:
            for issue in r["link_issues"][:5]:
                print(f"   链接: {issue}")
            if len(r["link_issues"]) > 5:
                print(f"   ... 还有 {len(r['link_issues'])-5} 个链接问题")
        print()


def main():
    parser = argparse.ArgumentParser(description="扫描知识库模块完整度")
    parser.add_argument("--kb-root", default=".", help="知识库根目录")
    parser.add_argument("--domain", default="my-platform", help="业务域名称")
    parser.add_argument("--module", help="只检查指定模块")
    parser.add_argument("--json", action="store_true", help="JSON 格式输出")
    parser.add_argument("--verbose", action="store_true", help="显示详细链接问题")
    args = parser.parse_args()

    kb_root = os.path.abspath(args.kb_root)

    if args.module:
        module_path = os.path.join(kb_root, "02-系统设计", args.domain, args.module)
        if not os.path.exists(module_path):
            print(f"❌ 模块不存在: {module_path}")
            sys.exit(1)
        results = [check_module(module_path, args.module)]
    else:
        results = scan_all_modules(kb_root, args.domain)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print_report(results, verbose=args.verbose)

    # 退出码：有 P0 问题（缺失必需文档）时返回 1
    has_missing = any(r["missing_docs"] for r in results)
    sys.exit(1 if has_missing else 0)


if __name__ == "__main__":
    main()
