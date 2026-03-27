"""
FastAPI 应用入口 - api_server.py
科室流转生态拓扑图 API 服务
"""

import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from api_routes import router

# 创建 FastAPI 应用
app = FastAPI(
    title="科室流转生态拓扑图 API",
    description="基于生态学指标分析科室间患者流转关系的 API 服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "科室流转生态拓扑图 API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
        "viewer": "/viewer",
    }


@app.get("/viewer", response_class=HTMLResponse)
async def get_viewer():
    """
    获取交互式拓扑图可视化页面

    返回 D3.js 实现的交互式科室流转拓扑图
    """
    # 获取 templates 目录的路径
    templates_path = Path(__file__).parent.parent / "templates"
    viewer_path = templates_path / "topology_viewer.html"

    if not viewer_path.exists():
        return HTMLResponse(
            content="<html><body><h1>Error: topology_viewer.html not found</h1></body></html>", status_code=404
        )

    with open(viewer_path, "r", encoding="utf-8") as f:
        content = f.read()

    return HTMLResponse(content=content)


def main():
    """启动 API 服务"""
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True, log_level="info")


if __name__ == "__main__":
    main()
