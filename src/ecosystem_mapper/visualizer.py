"""
可视化模块 - visualizer.py
生成生态拓扑图、生态位分布散点图、社区结构图、时序变化热力图
"""

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx

matplotlib.use("Agg")  # 非交互式后端
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False


# 生态位颜色映射
NICHE_COLORS = {
    "顶级捕食者": "#e74c3c",  # 红色
    "濒危物种": "#3498db",  # 蓝色
    "桥梁科室": "#f39c12",  # 橙色
    "普通科室": "#95a5a6",  # 灰色
}


def plot_topology(G: nx.DiGraph, centrality_df: pd.DataFrame, output_path: str) -> None:
    """
    生成科室流转拓扑图
    节点大小=患者流量，颜色=生态位类型
    """
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))

    # 获取生态位分类
    niche_dict = dict(zip(centrality_df["department"], centrality_df["ecological_niche"]))

    # 节点大小基于总流量
    total_flow = dict(
        centrality_df.set_index("department")["in_degree"] + centrality_df.set_index("department")["out_degree"]
    )
    node_sizes = [min(total_flow.get(n, 1) * 50, 3000) for n in G.nodes()]

    # 节点颜色
    node_colors = [NICHE_COLORS.get(niche_dict.get(n, "普通科室"), "#95a5a6") for n in G.nodes()]

    # 布局
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # 绘制边
    edges = G.edges(data=True)
    edge_weights = [d.get("weight", 1) for u, v, d in edges]
    max_weight = max(edge_weights) if edge_weights else 1
    edge_widths = [1 + (w / max_weight) * 3 for w in edge_weights]

    nx.draw_networkx_edges(G, pos, alpha=0.4, width=edge_widths, edge_color="gray", arrows=True, ax=ax)

    # 绘制节点
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color=node_colors, alpha=0.8, ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=8, font_family="sans-serif", ax=ax)

    # 添加图例
    legend_elements = [plt.scatter([], [], c=color, s=100, label=niche) for niche, color in NICHE_COLORS.items()]
    ax.legend(handles=legend_elements, loc="upper left", title="生态位类型")

    ax.set_title("科室流转生态拓扑图", fontsize=14, fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_niche_scatter(centrality_df: pd.DataFrame, output_path: str) -> None:
    """
    生成生态位分布散点图
    x=入度，y=出度，气泡大小=总流转量
    """
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    centrality_df["total_flow"] = centrality_df["in_degree"] + centrality_df["out_degree"]

    for niche in NICHE_COLORS.keys():
        subset = centrality_df[centrality_df["ecological_niche"] == niche]
        if len(subset) > 0:
            ax.scatter(
                subset["in_degree"],
                subset["out_degree"],
                s=subset["total_flow"] * 10 + 50,
                c=NICHE_COLORS[niche],
                label=niche,
                alpha=0.7,
            )

    # 添加标签
    for _, row in centrality_df.iterrows():
        ax.annotate(
            row["department"],
            (row["in_degree"], row["out_degree"]),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
        )

    ax.set_xlabel("入度（患者流入量）", fontsize=12)
    ax.set_ylabel("出度（患者流出量）", fontsize=12)
    ax.set_title("科室生态位分布散点图", fontsize=14, fontweight="bold")
    ax.legend(title="生态位类型")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_community(G: nx.DiGraph, communities: Dict[str, List[str]], output_path: str) -> None:
    """
    生成社区结构可视化图
    不同颜色=不同科室群落
    """
    fig, ax = plt.subplots(1, 1, figsize=(12, 10))

    # 为每个社区分配颜色
    community_colors = {}
    color_palette = ["#e74c3c", "#3498db", "#2ecc71", "#9b59b6", "#f1c40f", "#1abc9c", "#e67e22", "#34495e"]
    for i, community_id in enumerate(communities.keys()):
        color = color_palette[i % len(color_palette)]
        for dept in communities[community_id]:
            community_colors[dept] = color

    # 节点颜色
    node_colors = [community_colors.get(n, "#95a5a6") for n in G.nodes()]
    node_sizes = [300 + G.in_degree(n, weight="weight") * 20 + G.out_degree(n, weight="weight") * 20 for n in G.nodes()]

    # 布局
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # 绘制
    nx.draw_networkx_edges(G, pos, alpha=0.3, edge_color="gray", arrows=True, ax=ax)
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color=node_colors, alpha=0.8, ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=8, font_family="sans-serif", ax=ax)

    # 添加社区图例
    legend_elements = [
        plt.scatter([], [], c=color_palette[i % len(color_palette)], s=100, label=f"社区 {i + 1}")
        for i in range(len(communities))
    ]
    ax.legend(handles=legend_elements, loc="upper left", title="科室群落")

    ax.set_title("科室流转社区结构图", fontsize=14, fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_temporal_heatmap(df: pd.DataFrame, output_path: str, time_column: str = "transfer_time") -> None:
    """
    生成时序变化热力图
    """
    # 按天统计转科数量
    df["date"] = pd.to_datetime(df[time_column]).dt.date
    daily_counts = df.groupby(["date", "from_dept"]).size().unstack(fill_value=0)

    fig, ax = plt.subplots(figsize=(14, 8))
    im = ax.imshow(daily_counts.T, aspect="auto", cmap="YlOrRd")

    ax.set_yticks(range(len(daily_counts.columns)))
    ax.set_yticklabels(daily_counts.columns, fontsize=8)
    ax.set_xticks(range(0, len(daily_counts.index), max(1, len(daily_counts.index) // 10)))
    ax.set_xticklabels(
        [str(d) for d in daily_counts.index[:: max(1, len(daily_counts.index) // 10)]], rotation=45, fontsize=8
    )

    ax.set_xlabel("日期", fontsize=12)
    ax.set_ylabel("科室", fontsize=12)
    ax.set_title("科室流转时序热力图", fontsize=14, fontweight="bold")

    plt.colorbar(im, ax=ax, label="转科人数")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def save_figures(
    centrality_df: pd.DataFrame,
    G: nx.DiGraph,
    output_dir: str,
    formats: Optional[List[str]] = None,
    df: Optional[pd.DataFrame] = None,
) -> Dict[str, str]:
    """
    将图表保存为 PNG/SVG 文件

    Args:
        centrality_df: 中心性指标 DataFrame
        G: 网络图
        output_dir: 输出目录
        formats: 输出格式列表，默认 ['png']
        df: 原始 DataFrame（用于时序热力图，可选）

    Returns:
        Dict: 输出文件路径
    """
    if formats is None:
        formats = ["png"]

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_files = {}

    # 拓扑图
    for fmt in formats:
        topology_path = output_path / f"topology.{fmt}"
        plot_topology(G, centrality_df, str(topology_path))
        output_files[f"topology_{fmt}"] = str(topology_path)

    # 散点图
    for fmt in formats:
        scatter_path = output_path / f"niche_scatter.{fmt}"
        plot_niche_scatter(centrality_df, str(scatter_path))
        output_files[f"niche_scatter_{fmt}"] = str(scatter_path)

    # 社区图 - 需要先检测社区
    from ecosystem_mapper.ecology_metrics import detect_communities

    communities = detect_communities(G)
    for fmt in formats:
        community_path = output_path / f"community.{fmt}"
        plot_community(G, communities, str(community_path))
        output_files[f"community_{fmt}"] = str(community_path)

    # 时序热力图 - 需要原始 DataFrame
    if df is not None:
        for fmt in formats:
            heatmap_path = output_path / f"temporal_heatmap.{fmt}"
            plot_temporal_heatmap(df, str(heatmap_path))
            output_files[f"temporal_heatmap_{fmt}"] = str(heatmap_path)

    return output_files


def plot_comparison_barchart(
    comparison_data: pd.DataFrame, output_path: str, period1_label: str = "Q1", period2_label: str = "Q2"
) -> None:
    """
    生成时段对比柱状图
    对比两个时段各科室的入度和出度变化
    """
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))

    # 入度对比
    departments = comparison_data["department"].tolist()
    x = range(len(departments))
    width = 0.35

    in_before = comparison_data["in_degree_before"].values
    in_after = comparison_data["in_degree_after"].values

    ax1 = axes[0]
    ax1.bar([i - width / 2 for i in x], in_before, width, label=period1_label, color="#3498db", alpha=0.8)
    ax1.bar([i + width / 2 for i in x], in_after, width, label=period2_label, color="#e74c3c", alpha=0.8)
    ax1.set_xlabel("科室", fontsize=12)
    ax1.set_ylabel("入度（患者流入量）", fontsize=12)
    ax1.set_title(f"入度对比：{period1_label} vs {period2_label}", fontsize=14, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(departments, rotation=45, ha="right", fontsize=8)
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis="y")

    # 出度对比
    out_before = comparison_data["out_degree_before"].values
    out_after = comparison_data["out_degree_after"].values

    ax2 = axes[1]
    ax2.bar([i - width / 2 for i in x], out_before, width, label=period1_label, color="#3498db", alpha=0.8)
    ax2.bar([i + width / 2 for i in x], out_after, width, label=period2_label, color="#e74c3c", alpha=0.8)
    ax2.set_xlabel("科室", fontsize=12)
    ax2.set_ylabel("出度（患者流出量）", fontsize=12)
    ax2.set_title(f"出度对比：{period1_label} vs {period2_label}", fontsize=14, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(departments, rotation=45, ha="right", fontsize=8)
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis="y")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_change_heatmap(comparison_data: pd.DataFrame, output_path: str) -> None:
    """
    生成变化热力图
    展示各科室指标的变化情况（增加/减少）
    """
    # 选择变化的列
    change_cols = ["in_degree_change", "out_degree_change", "total_flow_change"]
    change_labels = ["入度变化", "出度变化", "总流量变化"]

    # 准备数据
    dept_count = len(comparison_data)
    fig, ax = plt.subplots(figsize=(8, max(8, dept_count * 0.5)))

    change_matrix = comparison_data[change_cols].values

    # 绘制热力图
    im = ax.imshow(
        change_matrix,
        aspect="auto",
        cmap="RdYlGn",
        vmin=-max(abs(change_matrix.max()), abs(change_matrix.min())),
        vmax=max(abs(change_matrix.max()), abs(change_matrix.min())) if change_matrix.size > 0 else 1,
    )

    ax.set_xticks(range(len(change_cols)))
    ax.set_xticklabels(change_labels, fontsize=10)
    ax.set_yticks(range(dept_count))
    ax.set_yticklabels(comparison_data["department"].tolist(), fontsize=9)

    # 添加数值标签
    for i in range(dept_count):
        for j in range(len(change_cols)):
            val = change_matrix[i, j]
            color = "white" if abs(val) > abs(change_matrix.max() / 2) else "black"
            ax.text(j, i, f"{val:.0f}", ha="center", va="center", color=color, fontsize=8)

    ax.set_title("科室流转指标变化热力图\n（绿色=增加，红色=减少）", fontsize=14, fontweight="bold")
    plt.colorbar(im, ax=ax, label="变化量")
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def plot_surge_decline_scatter(comparison_data: pd.DataFrame, output_path: str) -> None:
    """
    生成变活性散点图
    x=变化前总流量，y=变化后总流量，气泡大小=变化量
    """
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    comparison_data["total_flow_before"] = comparison_data["in_degree_before"] + comparison_data["out_degree_before"]
    comparison_data["total_flow_after"] = comparison_data["in_degree_after"] + comparison_data["out_degree_after"]

    # 颜色基于变化状态
    color_map = {"surge": "#2ecc71", "decline": "#e74c3c", "stable": "#95a5a6"}
    colors = [color_map.get(status, "#95a5a6") for status in comparison_data["activity_status"]]

    # 气泡大小
    sizes = (abs(comparison_data["total_flow_change"]) * 5 + 50).clip(50, 500)

    ax.scatter(
        comparison_data["total_flow_before"],
        comparison_data["total_flow_after"],
        s=sizes,
        c=colors,
        alpha=0.7,
        edgecolors="black",
    )

    # 添加标签
    for _, row in comparison_data.iterrows():
        ax.annotate(
            row["department"],
            (row["total_flow_before"], row["total_flow_after"]),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
        )

    # 添加对角线（无变化参考线）
    max_val = max(comparison_data["total_flow_before"].max(), comparison_data["total_flow_after"].max())
    ax.plot([0, max_val], [0, max_val], "k--", alpha=0.3, label="无变化线")

    ax.set_xlabel("变化前总流量", fontsize=12)
    ax.set_ylabel("变化后总流量", fontsize=12)
    ax.set_title(
        "科室流转活跃度变化散点图\n（绿色=突然变活跃，红色=突然沉寂，灰色=稳定）", fontsize=14, fontweight="bold"
    )
    ax.legend(["无变化线", "变活跃", "变沉寂", "稳定"], loc="upper left")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()


def save_comparison_figures(
    comparison_data: pd.DataFrame,
    output_dir: str,
    period1_label: str = "Q1",
    period2_label: str = "Q2",
    formats: Optional[List[str]] = None,
) -> Dict[str, str]:
    """
    保存时段对比的可视化图表

    Args:
        comparison_data: 对比数据 DataFrame
        output_dir: 输出目录
        period1_label: 第一个时段标签
        period2_label: 第二个时段标签
        formats: 输出格式列表

    Returns:
        Dict: 输出文件路径
    """
    if formats is None:
        formats = ["png"]

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_files = {}

    # 对比柱状图
    for fmt in formats:
        bar_path = output_path / f"comparison_barchart.{fmt}"
        plot_comparison_barchart(comparison_data, str(bar_path), period1_label, period2_label)
        output_files[f"comparison_barchart_{fmt}"] = str(bar_path)

    # 变化热力图
    for fmt in formats:
        heatmap_path = output_path / f"comparison_heatmap.{fmt}"
        plot_change_heatmap(comparison_data, str(heatmap_path))
        output_files[f"comparison_heatmap_{fmt}"] = str(heatmap_path)

    # 变活散点图
    for fmt in formats:
        scatter_path = output_path / f"surge_decline_scatter.{fmt}"
        plot_surge_decline_scatter(comparison_data, str(scatter_path))
        output_files[f"surge_decline_scatter_{fmt}"] = str(scatter_path)

    return output_files


def generate_topology_json(
    G: nx.DiGraph, centrality_df: pd.DataFrame, communities: Optional[Dict[str, List[str]]] = None
) -> Dict:
    """
    生成供前端使用的拓扑图 JSON 数据（节点、边、颜色、大小等）

    Args:
        G: 网络图
        centrality_df: 中心性指标 DataFrame
        communities: 社区划分结果（可选）

    Returns:
        Dict: 包含 nodes, edges, metadata 的拓扑图数据
    """
    niche_dict = dict(zip(centrality_df["department"], centrality_df["ecological_niche"]))
    # Convert to native Python int to avoid JSON serialization issues
    total_flow = {
        str(k): int(v)
        for k, v in (
            centrality_df.set_index("department")["in_degree"] + centrality_df.set_index("department")["out_degree"]
        ).items()
    }

    # 社区颜色映射
    community_color_map = {}
    COMMUNITY_COLORS = ["#e74c3c", "#3498db", "#2ecc71", "#9b59b6", "#f1c40f", "#1abc9c", "#e67e22", "#34495e"]
    if communities:
        for i, community_id in enumerate(communities.keys()):
            community_color_map[community_id] = COMMUNITY_COLORS[i % len(COMMUNITY_COLORS)]

    # 节点到社区的映射
    node_to_community = {}
    if communities:
        for community_id, depts in communities.items():
            for dept in depts:
                node_to_community[dept] = community_id

    # 计算节点大小的缩放因子
    max_flow = max(total_flow.values()) if total_flow else 1
    min_flow = min(total_flow.values()) if total_flow else 0
    flow_range = max_flow - min_flow if max_flow > min_flow else 1

    nodes = []
    for node in G.nodes():
        niche = niche_dict.get(node, "普通科室")
        flow = total_flow.get(node, 0)
        # 缩放节点大小到 20-80 范围（转换为 native float）
        size = float(20 + ((flow - min_flow) / flow_range) * 60)

        node_data = {
            "id": node,
            "label": node,
            "niche": niche,
            "color": NICHE_COLORS.get(niche, "#95a5a6"),
            "size": size,
            "flow": flow,
            "in_degree": int(centrality_df[centrality_df["department"] == node]["in_degree"].values[0])
            if len(centrality_df[centrality_df["department"] == node]) > 0
            else 0,
            "out_degree": int(centrality_df[centrality_df["department"] == node]["out_degree"].values[0])
            if len(centrality_df[centrality_df["department"] == node]) > 0
            else 0,
            "pagerank": float(centrality_df[centrality_df["department"] == node]["pagerank"].values[0])
            if len(centrality_df[centrality_df["department"] == node]) > 0
            else 0,
            "betweenness_centrality": float(
                centrality_df[centrality_df["department"] == node]["betweenness_centrality"].values[0]
            )
            if len(centrality_df[centrality_df["department"] == node]) > 0
            else 0,
        }

        # 添加社区信息
        if communities:
            community_id = node_to_community.get(node)
            if community_id is not None:
                node_data["community"] = community_id
                node_data["community_color"] = community_color_map.get(community_id, "#95a5a6")

        nodes.append(node_data)

    edges = []
    edge_weights = [d.get("weight", 1) for u, v, d in G.edges(data=True)] if G.edges() else [1]
    max_weight = float(max(edge_weights)) if edge_weights else 1.0

    for u, v, d in G.edges(data=True):
        weight = int(d.get("weight", 1))
        edges.append(
            {
                "source": u,
                "target": v,
                "weight": weight,
                "width": float(1 + (weight / max_weight) * 5),  # 边宽度基于权重
            }
        )

    return {
        "nodes": nodes,
        "edges": edges,
        "metadata": {
            "num_nodes": G.number_of_nodes(),
            "num_edges": G.number_of_edges(),
            "network_density": float(nx.density(G)) if G.number_of_nodes() > 0 else 0.0,
        },
    }
