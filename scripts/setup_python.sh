#!/bin/bash
# Python 环境安装脚本 (Linux/Mac)
# 用法: ./scripts/setup_python.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "========================================"
echo "科室流转生态拓扑图 - Python 环境安装"
echo "========================================"

# 检查 Python 版本
echo "[1/5] 检查 Python 版本..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo "错误: 需要 Python 3.9 或更高版本，当前版本: $PYTHON_VERSION"
    exit 1
fi
echo "✓ Python 版本: $PYTHON_VERSION (满足要求)"

# 创建 .env 文件
echo "[2/5] 配置环境变量..."
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    if [ -f "$PROJECT_ROOT/.env.example" ]; then
        cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
        echo "✓ 已从 .env.example 创建 .env 文件"
        echo "  请编辑 .env 填入您的 OPENAI_API_KEY"
    else
        echo "警告: 未找到 .env.example，跳过环境变量配置"
    fi
else
    echo "✓ .env 文件已存在，跳过"
fi

# 创建虚拟环境
echo "[3/5] 创建 Python 虚拟环境..."
cd "$PROJECT_ROOT"
if [ -d "venv" ]; then
    echo "✓ 虚拟环境 venv 已存在，跳过创建"
else
    python3 -m venv venv
    echo "✓ 虚拟环境创建成功"
fi

# 激活虚拟环境
echo "[4/5] 安装依赖包..."
source "$PROJECT_ROOT/venv/bin/activate"
pip install --upgrade pip
pip install -r "$PROJECT_ROOT/requirements.txt"
echo "✓ 依赖安装完成"

# 验证安装
echo "[5/5] 验证安装..."
python -c "import networkx; import matplotlib; import pandas; import numpy; import scipy; import click; import dotenv; import openai; import fastapi; import uvicorn; import pydantic; print('OK')"

if [ $? -eq 0 ]; then
    echo "✓ 所有依赖验证通过"
else
    echo "错误: 依赖验证失败"
    exit 1
fi

echo ""
echo "========================================"
echo "安装完成!"
echo "========================================"
echo ""
echo "激活虚拟环境: source venv/bin/activate"
echo "运行 CLI: python -m ecosystem_mapper.cli --help"
echo ""