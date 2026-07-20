#!/bin/bash
# 从 GitHub 同步到公司仓库
# 使用方式: ./scripts/sync-to-company.sh

set -e

echo "=== 两仪库：GitHub → 公司仓库同步 ==="
echo ""

# 检查 remote 是否存在
if ! git remote | grep -q "^company$"; then
    echo "❌ 公司仓库 remote 不存在"
    echo "请先添加: git remote add company http://10.238.160.108/99knowledge/ai-knowledge-base-methodology.git"
    exit 1
fi

# 获取最新 GitHub 状态
echo "1. 从 GitHub 获取最新状态..."
git fetch origin

# 检查本地是否有未提交更改
if ! git diff-index --quiet HEAD --; then
    echo "❌ 本地有未提交更改，请先提交或暂存"
    exit 1
fi

# 更新 main 分支
echo "2. 更新本地 main 分支..."
git checkout main
git pull origin main

# 推送到公司仓库
echo "3. 推送到公司仓库..."
git push company main

echo ""
echo "✅ 同步完成！"
echo "GitHub: $(git remote get-url origin)"
echo "公司库: $(git remote get-url company)"
