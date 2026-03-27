"""
网络构建模块 - network_builder.py
基于转科记录构建有向加权流转网络图
"""

import json
from typing import Dict, List, Optional

import networkx as nx
import pandas as pd


def build_transfer_network(df: pd.DataFrame) -> nx.DiGraph:
    """
    基于 DataFrame 构建有向加权流转网络

    Args:
        df: 标准化的转科记录 DataFrame

    Returns:
        networkx.DiGraph 有向加权图
    """
    G = nx.DiGraph()

    # 按源科室和目标科室统计转科人数
    transfer_counts = df.groupby(["from_dept", "to_dept"]).size().reset_index(name="weight")

    # 添加节点和边
    all_depts = set(df["from_dept"].unique()) | set(df["to_dept"].unique())
    G.add_nodes_from(all_depts)

    for _, row in transfer_counts.iterrows():
        G.add_edge(row["from_dept"], row["to_dept"], weight=row["weight"])

    return G


def add_edge_weight(G: nx.DiGraph, df: pd.DataFrame) -> nx.DiGraph:
    """
    统计双向转科患者数量作为边权重（如果边已存在则累加）
    """
    for _, row in df.iterrows():
        from_dept = row["from_dept"]
        to_dept = row["to_dept"]

        if G.has_edge(from_dept, to_dept):
            G[from_dept][to_dept]["weight"] += 1
        else:
            G.add_edge(from_dept, to_dept, weight=1)

    return G


def slice_by_time(df: pd.DataFrame, start_date: Optional[str] = None, end_date: Optional[str] = None) -> pd.DataFrame:
    """
    按时间窗口切片数据

    Args:
        df: 转科记录 DataFrame
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)

    Returns:
        切片后的 DataFrame
    """
    if start_date:
        df = df[df["transfer_time"] >= pd.to_datetime(start_date)]
    if end_date:
        df = df[df["transfer_time"] <= pd.to_datetime(end_date)]

    return df


def merge_networks(graphs: List[nx.DiGraph]) -> nx.DiGraph:
    """
    合并多个时段子图

    Args:
        graphs: 多个 networkx.DiGraph 对象

    Returns:
        合并后的网络图
    """
    merged = nx.DiGraph()

    for G in graphs:
        merged = nx.compose(merged, G)

    return merged


def export_network_to_json(G: nx.DiGraph, output_path: str) -> None:
    """
    导出网络数据为 JSON（供可视化使用）

    Args:
        G: networkx.DiGraph 对象
        output_path: 输出 JSON 文件路径
    """
    data = {
        "nodes": [{"id": node, "label": node} for node in G.nodes()],
        "edges": [{"source": u, "target": v, "weight": d.get("weight", 1)} for u, v, d in G.edges(data=True)],
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def build_hospital_networks(df: pd.DataFrame) -> Dict[str, nx.DiGraph]:
    """
    为每个院区分别构建流转网络

    Args:
        df: 标准化的转科记录 DataFrame，需包含 hospital_id 字段

    Returns:
        Dict[str, nx.DiGraph]，key 为院区 ID，value 为该院区的网络图
    """
    if "hospital_id" not in df.columns:
        # 如果没有 hospital_id 字段，所有数据作为一个网络
        return {"default": build_transfer_network(df)}

    hospitals = df["hospital_id"].dropna().unique()
    networks = {}

    for hospital_id in hospitals:
        hospital_df = df[df["hospital_id"] == hospital_id]
        networks[str(hospital_id)] = build_transfer_network(hospital_df)

    return networks


def merge_hospital_networks(networks: Dict[str, nx.DiGraph]) -> nx.DiGraph:
    """
    合并多个院区的网络图

    Args:
        networks: Dict[str, nx.DiGraph]，key 为院区 ID

    Returns:
        合并后的网络图
    """
    merged = nx.DiGraph()

    for hospital_id, G in networks.items():
        # 为节点添加院区属性
        for node in G.nodes():
            merged.add_node(node, hospital_id=hospital_id)

        # 合并边
        for u, v, data in G.edges(data=True):
            if merged.has_edge(u, v):
                merged[u][v]["weight"] += data.get("weight", 1)
            else:
                merged.add_edge(u, v, weight=data.get("weight", 1), hospital_id=hospital_id)

    return merged
