#!/bin/bash

echo "🚀 Starting Cook Tool..."
echo ""

# 检查 frontend/node_modules 是否存在
if [ ! -d "frontend/node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    cd frontend && npm install && cd ..
    echo ""
fi

# 启动后端和前端
echo "🔧 Starting backend and frontend..."
echo ""

# 使用 trap 确保 Ctrl+C 时能同时关闭两个进程
trap 'kill $(jobs -p) 2>/dev/null' EXIT

# 启动后端
echo "▶️  Backend starting at http://localhost:8000"
uv run uvicorn cook_tool.main:app --reload --host 0.0.0.0 --port 8000 &

# 等待后端启动
sleep 2

# 启动前端
echo "▶️  Frontend starting at http://localhost:5173"
cd frontend && npm run dev &

# 等待所有后台进程
wait
