"""
生态指标计算模块 - ecology_metrics.py
计算生态学指标：入度/出度、中介中心性、PageRank、模块度等
"""

from collections import defaultdict
from typing import Dict, List

import networkx as nx
import pandas as pd


def calculate_centrality(G: nx.DiGraph) -> pd.DataFrame:
    """
    计算入度/出度、中介中心性、PageRank

    Returns:
        DataFrame: 包含各科室的中心性指标
    """
    # 入度和出度
    in_degree = dict(G.in_degree(weight="weight"))
    out_degree = dict(G.out_degree(weight="weight"))

    # 中介中心性
    betweenness = nx.betweenness_centrality(G, weight="weight")

    # PageRank
    pagerank = nx.pagerank(G, weight="weight")

    # 整理为 DataFrame
    metrics = []
    for node in G.nodes():
        metrics.append(
            {
                "department": node,
                "in_degree": in_degree.get(node, 0),
                "out_degree": out_degree.get(node, 0),
                "betweenness_centrality": betweenness.get(node, 0),
                "pagerank": pagerank.get(node, 0),
            }
        )

    # 确保即使空图也返回正确的列结构
    if not metrics:
        return pd.DataFrame(columns=["department", "in_degree", "out_degree", "betweenness_centrality", "pagerank"])

    return pd.DataFrame(metrics)


def detect_communities(G: nx.DiGraph) -> Dict[str, List[str]]:
    """
    使用 Louvain 算法进行社区发现，识别科室群落

    Returns:
        Dict: {community_id: [department_list]}
    """
    # Louvain 社区发现
    try:
        import community as community_louvain

        partition = community_louvain.best_partition(G.to_undirected(), weight="weight")
    except ImportError:
        # 如果没有 community 包，使用网络自带的模块化方法
        from networkx.algorithms.community import greedy_modularity_communities

        communities = list(greedy_modularity_communities(G.to_undirected(), weight="weight"))
        partition = {}
        for i, community in enumerate(communities):
            for node in community:
                partition[node] = i

    # 按社区分组
    communities_dict = defaultdict(list)
    for node, community_id in partition.items():
        communities_dict[community_id].append(node)

    return dict(communities_dict)


def calculate_network_metrics(G: nx.DiGraph) -> Dict[str, float]:
    """
    计算网络密度、平均路径长度、聚类系数

    Returns:
        Dict: 网络级指标
    """
    metrics = {
        "density": nx.density(G),
        "num_nodes": G.number_of_nodes(),
        "num_edges": G.number_of_edges(),
    }

    # 平均路径长度（仅对非空且强连通图，弱连通图可能有不可达节点对）
    if G.number_of_nodes() == 0:
        metrics["avg_path_length"] = float("inf")
    else:
        try:
            # 对于非强连通图，average_shortest_path_length 会抛出异常
            metrics["avg_path_length"] = nx.average_shortest_path_length(G)
        except (nx.NetworkXError, nx.NetworkXPointlessConcept):
            # 图不连通或无法计算时，使用可达节点对的最短路径平均值
            metrics["avg_path_length"] = None

    # 聚类系数（空图无法计算，返回0）
    try:
        metrics["avg_clustering"] = nx.average_clustering(G.to_undirected(), weight="weight")
    except ZeroDivisionError:
        metrics["avg_clustering"] = 0.0

    return metrics


def classify_ecological_niche(G: nx.DiGraph, centrality_df: pd.DataFrame) -> pd.DataFrame:
    """
    基于生态学指标将科室分类为「顶级捕食者」「濒危物种」「桥梁科室」「普通科室」

    - 顶级捕食者: 出度高（患者流出多）、入度低
    - 濒危物种: 入度高（患者流入多）、出度低
    - 桥梁科室: 中介中心性高
    - 普通科室: 其他
    """

    def classify(row):
        out_d = row["out_degree"]
        in_d = row["in_degree"]
        betweenness = row["betweenness_centrality"]
        total_flow = out_d + in_d

        if total_flow == 0:
            return "普通科室"

        # 顶级捕食者: 出度占比高
        if out_d > 0 and out_d / total_flow > 0.7:
            return "顶级捕食者"
        # 濒危物种: 入度占比高
        if in_d > 0 and in_d / total_flow > 0.7:
            return "濒危物种"
        # 桥梁科室: 中介中心性高
        if betweenness > 0.15:
            return "桥梁科室"

        return "普通科室"

    centrality_df["ecological_niche"] = centrality_df.apply(classify, axis=1)
    return centrality_df


def calculate_temporal_change(G_before: nx.DiGraph, G_after: nx.DiGraph) -> Dict[str, Dict[str, float]]:
    """
    计算两个时段间的指标变化

    Returns:
        Dict: 各科室指标变化
    """
    metrics_before = calculate_centrality(G_before)
    metrics_after = calculate_centrality(G_after)

    changes = {}
    for dept in set(metrics_before["department"]) | set(metrics_after["department"]):
        before_row = metrics_before[metrics_before["department"] == dept]
        after_row = metrics_after[metrics_after["department"] == dept]

        before_in = before_row["in_degree"].values[0] if len(before_row) > 0 else 0
        after_in = after_row["in_degree"].values[0] if len(after_row) > 0 else 0
        before_out = before_row["out_degree"].values[0] if len(before_row) > 0 else 0
        after_out = after_row["out_degree"].values[0] if len(after_row) > 0 else 0

        changes[dept] = {
            "in_degree_change": after_in - before_in,
            "out_degree_change": after_out - before_out,
        }

    return changes


def compare_temporal_changes(
    G_before: nx.DiGraph, G_after: nx.DiGraph, centrality_before: pd.DataFrame, centrality_after: pd.DataFrame
) -> Dict[str, any]:
    """
    扩展的时段对比分析：比较两个时段的科室流转网络差异，
    识别变化的科室（突然变活跃/突然沉寂）

    Returns:
        Dict: 包含对比结果的完整分析报告
    """
    # 计算基础指标变化
    metrics_before = calculate_centrality(G_before)
    metrics_after = calculate_centrality(G_after)

    # 合并两个时段的数据进行对比
    merged = metrics_before.merge(metrics_after, on="department", suffixes=("_before", "_after"), how="outer").fillna(0)

    # 计算变化量
    merged["in_degree_change"] = merged["in_degree_after"] - merged["in_degree_before"]
    merged["out_degree_change"] = merged["out_degree_after"] - merged["out_degree_before"]
    merged["total_flow_change"] = merged["in_degree_change"] + merged["out_degree_change"]
    merged["betweenness_change"] = merged["betweenness_centrality_after"] - merged["betweenness_centrality_before"]
    merged["pagerank_change"] = merged["pagerank_after"] - merged["pagerank_before"]

    # 计算变化率（百分比）
    merged["in_degree_pct"] = (
        (merged["in_degree_after"] - merged["in_degree_before"]) / merged["in_degree_before"].replace(0, 1) * 100
    ).clip(-1000, 1000)  # 限制极端值

    merged["out_degree_pct"] = (
        (merged["out_degree_after"] - merged["out_degree_before"]) / merged["out_degree_before"].replace(0, 1) * 100
    ).clip(-1000, 1000)

    # 识别突然变活跃/沉寂的科室
    merged["activity_status"] = "stable"
    threshold = 0.5  # 变化阈值

    # 突然变活跃：总流量增加超过阈值
    merged.loc[
        merged["total_flow_change"]
        > threshold * merged["in_degree_before"].mean() + merged["out_degree_before"].mean(),
        "activity_status",
    ] = "surge"
    # 突然沉寂：总流量减少超过阈值
    avg_before = (merged["in_degree_before"] + merged["out_degree_before"]).mean()
    merged.loc[merged["total_flow_change"] < -threshold * avg_before, "activity_status"] = "decline"

    # 生态位变化
    niche_before = dict(zip(centrality_before["department"], centrality_before["ecological_niche"]))
    niche_after = dict(zip(centrality_after["department"], centrality_after["ecological_niche"]))

    merged["niche_before"] = merged["department"].map(niche_before).fillna("普通科室")
    merged["niche_after"] = merged["department"].map(niche_after).fillna("普通科室")
    merged["niche_changed"] = merged["niche_before"] != merged["niche_after"]

    # 分类汇总
    comparison_summary = {
        "total_departments": len(merged),
        "departments_in_both": len(merged[(merged["in_degree_before"] > 0) | (merged["out_degree_before"] > 0)]),
        "departments_surge": len(merged[merged["activity_status"] == "surge"]),
        "departments_decline": len(merged[merged["activity_status"] == "decline"]),
        "departments_niche_changed": len(merged[merged["niche_changed"]]),
        "avg_flow_change": float(merged["total_flow_change"].mean()),
        "max_surge_dept": merged.loc[merged["total_flow_change"].idxmax(), "department"] if len(merged) > 0 else None,
        "max_surge_value": float(merged["total_flow_change"].max()) if len(merged) > 0 else 0,
        "max_decline_dept": merged.loc[merged["total_flow_change"].idxmin(), "department"] if len(merged) > 0 else None,
        "max_decline_value": float(merged["total_flow_change"].min()) if len(merged) > 0 else 0,
    }

    # 网络整体变化
    net_metrics_before = calculate_network_metrics(G_before)
    net_metrics_after = calculate_network_metrics(G_after)

    network_comparison = {
        "density_change": net_metrics_after["density"] - net_metrics_before["density"],
        "nodes_change": net_metrics_after["num_nodes"] - net_metrics_before["num_nodes"],
        "edges_change": net_metrics_after["num_edges"] - net_metrics_before["num_edges"],
    }

    return {
        "department_comparison": merged.to_dict("records"),
        "summary": comparison_summary,
        "network_comparison": network_comparison,
        "net_metrics_before": net_metrics_before,
        "net_metrics_after": net_metrics_after,
    }
