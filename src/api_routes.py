"""
API 路由定义 - api_routes.py
提供 HTTP API 接口供 TypeScript CLI 调用
"""

import os
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


import networkx as nx
import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from models import (
    CommunityResponse,
    DepartmentMetrics,
    EcologyAnalyzeRequest,
    EcologyMetricsResponse,
    LLMReportResponse,
    TopologyDataResponse,
    TopologyEdge,
    TopologyNode,
    TransferUploadRequest,
    TransferUploadResponse,
)

# 路由实例
router = APIRouter()

# 全局状态存储（实际项目中应使用数据库）
_global_data = {
    "transfer_df": None,
    "network": None,
    "metrics": None,
    "communities": None,
}


def get_ecosystem_modules():
    """动态导入生态分析模块"""
    from ecosystem_mapper import data_loader, ecology_metrics, llm_reporter, network_builder

    return data_loader, network_builder, ecology_metrics, llm_reporter


@router.post("/api/transfer/upload", response_model=TransferUploadResponse)
async def upload_transfer_data(request: TransferUploadRequest):
    """
    上传转科数据

    接收 CSV/JSON 格式的转科记录，存储在内存中供后续分析使用
    """
    try:
        data_loader, _, _, _ = get_ecosystem_modules()

        # 将请求记录转换为 DataFrame
        records = [r.model_dump() for r in request.records]
        df = pd.DataFrame(records)

        # 数据清洗
        df = data_loader._clean_data(df)

        # 验证数据
        data_loader.validate_data(df)

        # 按院区过滤（如指定）
        if request.hospital_id:
            df = df[df.get("hospital_id", None) == request.hospital_id]

        # 存储到全局状态
        _global_data["transfer_df"] = df

        return TransferUploadResponse(success=True, message="数据上传成功", records_count=len(df))

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"数据上传失败: {str(e)}")


@router.post("/api/transfer/upload-file", response_model=TransferUploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """
    通过文件上传转科数据

    支持 CSV、JSON、Excel 格式
    """
    try:
        data_loader, _, _, _ = get_ecosystem_modules()

        # 读取文件内容
        content = await file.read()

        # 根据文件类型加载数据
        suffix = Path(file.filename).suffix.lower()
        import tempfile

        with tempfile.NamedTemporaryFile(mode="wb", suffix=suffix, delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            df = data_loader.load_transfer_data(tmp_path)
            _global_data["transfer_df"] = df

            return TransferUploadResponse(success=True, message=f"文件 {file.filename} 上传成功", records_count=len(df))
        finally:
            os.unlink(tmp_path)

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件上传失败: {str(e)}")


@router.post("/api/ecology/analyze", response_model=EcologyMetricsResponse)
async def analyze_ecology(request: EcologyAnalyzeRequest = None):
    """
    执行生态分析

    基于已上传的转科数据，计算生态学指标
    """
    try:
        _, network_builder, ecology_metrics_mod, _ = get_ecosystem_modules()

        if _global_data.get("transfer_df") is None:
            raise HTTPException(status_code=400, detail="请先上传转科数据")

        df = _global_data["transfer_df"]

        # 按院区过滤（如指定）
        if request and request.hospital_id:
            df = df[df.get("hospital_id", None) == request.hospital_id]

        # 构建网络
        G = network_builder.build_transfer_network(df)
        _global_data["network"] = G

        # 计算中心性指标
        centrality_df = ecology_metrics_mod.calculate_centrality(G)

        # 分类生态位
        centrality_df = ecology_metrics_mod.classify_ecological_niche(G, centrality_df)

        # 计算网络级指标（处理非连通图情况）
        try:
            network_metrics = ecology_metrics_mod.calculate_network_metrics(G)
        except Exception:
            # 对于非连通图，使用基础指标
            network_metrics = {
                "density": nx.density(G),
                "num_nodes": G.number_of_nodes(),
                "num_edges": G.number_of_edges(),
                "avg_path_length": float("inf"),
                "avg_clustering": 0.0,
            }

        # 处理 avg_path_length 为 None 的情况（非连通图）
        if network_metrics.get("avg_path_length") is None or network_metrics.get("avg_path_length") == float("inf"):
            network_metrics["avg_path_length"] = 0.0  # 使用 0 表示不可计算

        # 检测社区
        communities = ecology_metrics_mod.detect_communities(G)
        _global_data["communities"] = communities

        # 转换为响应格式
        departments = [
            DepartmentMetrics(
                department=row["department"],
                in_degree=float(row["in_degree"]),
                out_degree=float(row["out_degree"]),
                betweenness_centrality=float(row["betweenness_centrality"]),
                pagerank=float(row["pagerank"]),
                ecological_niche=row["ecological_niche"],
            )
            for _, row in centrality_df.iterrows()
        ]

        _global_data["metrics"] = {
            "num_nodes": network_metrics["num_nodes"],
            "num_edges": network_metrics["num_edges"],
            "density": network_metrics["density"],
            "avg_path_length": network_metrics.get("avg_path_length", 0),
            "avg_clustering": network_metrics.get("avg_clustering", 0),
            "departments": departments,
        }

        return EcologyMetricsResponse(
            num_nodes=network_metrics["num_nodes"],
            num_edges=network_metrics["num_edges"],
            density=network_metrics["density"],
            avg_path_length=network_metrics.get("avg_path_length", 0),
            avg_clustering=network_metrics.get("avg_clustering", 0),
            departments=departments,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/api/ecology/topology", response_model=TopologyDataResponse)
async def get_topology():
    """
    获取拓扑图数据

    返回节点、边和指标数据，供前端可视化使用
    """
    try:
        _, _, ecology_metrics_mod, _ = get_ecosystem_modules()

        if _global_data.get("network") is None:
            raise HTTPException(status_code=400, detail="请先执行分析")

        G = _global_data["network"]
        raw_communities = _global_data.get("communities", {})
        # 转换社区 ID 为字符串（Louvain 算法返回整数键）
        communities = {str(k): v for k, v in raw_communities.items()}
        metrics = _global_data.get("metrics")

        # 节点颜色映射
        niche_colors = {"顶级捕食者": "#e74c3c", "濒危物种": "#3498db", "桥梁科室": "#f39c12", "普通科室": "#27ae60"}

        # 社区颜色映射
        community_color_map = {}
        COMMUNITY_COLORS = ["#e74c3c", "#3498db", "#2ecc71", "#9b59b6", "#f1c40f", "#1abc9c", "#e67e22", "#34495e"]
        for i, community_id in enumerate(communities.keys()):
            community_color_map[str(community_id)] = COMMUNITY_COLORS[i % len(COMMUNITY_COLORS)]

        # 节点到社区的映射
        node_to_community = {}
        for community_id, depts in communities.items():
            for dept in depts:
                node_to_community[dept] = str(community_id)

        # 生成节点
        nodes = []
        for node in G.nodes():
            # 查找该科室的生态位和相关指标
            niche = "普通科室"
            in_degree = 0.0
            out_degree = 0.0
            pagerank = 0.0
            betweenness_centrality = 0.0

            if metrics and metrics.get("departments"):
                for dept in metrics["departments"]:
                    if dept.department == node:
                        niche = dept.ecological_niche
                        in_degree = dept.in_degree
                        out_degree = dept.out_degree
                        pagerank = dept.pagerank
                        betweenness_centrality = dept.betweenness_centrality
                        break

            # 计算节点大小（基于度）
            degree = G.in_degree(node, weight="weight") + G.out_degree(node, weight="weight")

            # 获取社区信息
            community_id = node_to_community.get(node)
            community_color = community_color_map.get(str(community_id)) if community_id else None

            nodes.append(
                TopologyNode(
                    id=node,
                    label=node,
                    size=float(max(degree, 1)) * 10,
                    color=niche_colors.get(niche, "#666666"),
                    niche=niche,
                    in_degree=in_degree,
                    out_degree=out_degree,
                    pagerank=pagerank,
                    betweenness_centrality=betweenness_centrality,
                    community=int(community_id) if community_id else None,
                    community_color=community_color,
                )
            )

        # 生成边
        edges = []
        for u, v, d in G.edges(data=True):
            edges.append(TopologyEdge(source=u, target=v, weight=float(d.get("weight", 1))))

        # 获取网络指标
        if metrics:
            network_metrics = {
                "num_nodes": metrics["num_nodes"],
                "num_edges": metrics["num_edges"],
                "density": metrics["density"],
                "avg_path_length": metrics.get("avg_path_length", 0) or 0,
                "avg_clustering": metrics.get("avg_clustering", 0),
            }
            departments = metrics.get("departments", [])
        else:
            network_metrics = ecology_metrics_mod.calculate_network_metrics(G)
            # 处理 avg_path_length 为 None 的情况
            if network_metrics and network_metrics.get("avg_path_length") is None:
                network_metrics["avg_path_length"] = 0
            departments = []

        return TopologyDataResponse(
            nodes=nodes,
            edges=edges,
            metrics=EcologyMetricsResponse(
                num_nodes=network_metrics["num_nodes"],
                num_edges=network_metrics["num_edges"],
                density=network_metrics["density"],
                avg_path_length=network_metrics.get("avg_path_length", 0),
                avg_clustering=network_metrics.get("avg_clustering", 0),
                departments=departments,
            ),
            communities=communities,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取拓扑数据失败: {str(e)}")


@router.get("/api/ecology/report", response_model=LLMReportResponse)
async def get_llm_report():
    """
    获取 LLM 生成的叙述性分析报告

    基于生态指标数据生成结构化分析报告
    """
    try:
        _, _, ecology_metrics_mod, llm_reporter_mod = get_ecosystem_modules()

        if _global_data.get("metrics") is None:
            raise HTTPException(status_code=400, detail="请先执行分析")

        metrics = _global_data["metrics"]
        communities = _global_data.get("communities", {})

        # 构建科室分类字典
        department_classification = {}
        if metrics and metrics.get("departments"):
            for dept in metrics["departments"]:
                department_classification[dept.department] = {
                    "in_degree": dept.in_degree,
                    "out_degree": dept.out_degree,
                    "betweenness_centrality": dept.betweenness_centrality,
                    "pagerank": dept.pagerank,
                    "ecological_niche": dept.ecological_niche,
                }

        # 构建拓扑数据
        topology_data = {
            "communities": communities,
            "num_nodes": metrics.get("num_nodes", 0),
            "num_edges": metrics.get("num_edges", 0),
        }

        # 生成执行摘要
        executive_summary = llm_reporter_mod.generate_executive_summary(metrics, department_classification)

        # 生成预警
        alerts = llm_reporter_mod.generate_department_alerts(department_classification)

        # 生成优化建议
        suggestions = llm_reporter_mod.generate_optimization_suggestions(metrics, department_classification)

        # 调用 LLM 生成报告
        prompt = llm_reporter_mod.build_analysis_prompt(metrics, topology_data, department_classification)
        report = llm_reporter_mod.call_llm_api(prompt)
        is_fallback = "模板报告" in report or "LLM API" in report

        return LLMReportResponse(
            success=True,
            report=report,
            executive_summary=executive_summary,
            alerts=alerts,
            suggestions=suggestions,
            is_fallback=is_fallback,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@router.get("/api/ecology/communities", response_model=CommunityResponse)
async def get_communities():
    """
    获取科室社区发现结果
    """
    try:
        if _global_data.get("communities") is None:
            raise HTTPException(status_code=400, detail="请先执行分析")

        raw_communities = _global_data["communities"]
        communities = {str(k): v for k, v in raw_communities.items()}
        return CommunityResponse(communities=communities)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取社区数据失败: {str(e)}")


@router.get("/api/health")
async def health_check():
    """
    健康检查接口
    """
    from datetime import datetime

    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "version": "1.0.0"}
