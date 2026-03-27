"""
测试可视化模块 - test_visualizer.py
"""

import pytest
import networkx as nx
import pandas as pd
import json
import tempfile
import os
from pathlib import Path

# 导入被测试模块
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from ecosystem_mapper.visualizer import (
    plot_topology,
    plot_niche_scatter,
    plot_community,
    plot_temporal_heatmap,
    save_figures,
    generate_topology_json,
    NICHE_COLORS
)


@pytest.fixture
def sample_graph():
    """创建一个示例网络图"""
    G = nx.DiGraph()
    G.add_edge('内科', '外科', weight=10)
    G.add_edge('外科', '内科', weight=5)
    G.add_edge('内科', '儿科', weight=8)
    G.add_edge('儿科', '妇产科', weight=3)
    G.add_edge('急诊科', '内科', weight=15)
    G.add_edge('急诊科', '外科', weight=12)
    return G


@pytest.fixture
def sample_centrality_df():
    """创建示例中心性指标 DataFrame"""
    return pd.DataFrame([
        {'department': '内科', 'in_degree': 20, 'out_degree': 18,
         'betweenness_centrality': 0.3, 'pagerank': 0.15, 'ecological_niche': '桥梁科室'},
        {'department': '外科', 'in_degree': 17, 'out_degree': 5,
         'betweenness_centrality': 0.1, 'pagerank': 0.12, 'ecological_niche': '濒危物种'},
        {'department': '儿科', 'in_degree': 8, 'out_degree': 3,
         'betweenness_centrality': 0.05, 'pagerank': 0.08, 'ecological_niche': '普通科室'},
        {'department': '妇产科', 'in_degree': 3, 'out_degree': 0,
         'betweenness_centrality': 0.01, 'pagerank': 0.05, 'ecological_niche': '顶级捕食者'},
        {'department': '急诊科', 'in_degree': 0, 'out_degree': 27,
         'betweenness_centrality': 0.25, 'pagerank': 0.2, 'ecological_niche': '顶级捕食者'},
    ])


@pytest.fixture
def sample_communities():
    """创建示例社区划分"""
    return {
        0: ['内科', '外科'],
        1: ['儿科', '妇产科'],
        2: ['急诊科']
    }


class TestPlotTopology:
    """测试 plot_topology 函数"""

    def test_plot_topology_creates_file(self, sample_graph, sample_centrality_df, tmp_path):
        """测试拓扑图能够成功创建"""
        output_path = tmp_path / 'topology.png'
        plot_topology(sample_graph, sample_centrality_df, str(output_path))

        assert output_path.exists(), "拓扑图文件应该被创建"

    def test_plot_topology_with_empty_graph(self, tmp_path):
        """测试空图的情况"""
        G = nx.DiGraph()
        empty_df = pd.DataFrame(columns=['department', 'in_degree', 'out_degree',
                                          'betweenness_centrality', 'pagerank', 'ecological_niche'])
        output_path = tmp_path / 'topology_empty.png'
        plot_topology(G, empty_df, str(output_path))

        assert output_path.exists(), "空图拓扑图文件应该被创建"


class TestPlotNicheScatter:
    """测试 plot_niche_scatter 函数"""

    def test_plot_niche_scatter_creates_file(self, sample_centrality_df, tmp_path):
        """测试生态位散点图能够成功创建"""
        output_path = tmp_path / 'niche_scatter.png'
        plot_niche_scatter(sample_centrality_df, str(output_path))

        assert output_path.exists(), "散点图文件应该被创建"


class TestPlotCommunity:
    """测试 plot_community 函数"""

    def test_plot_community_creates_file(self, sample_graph, sample_communities, tmp_path):
        """测试社区结构图能够成功创建"""
        output_path = tmp_path / 'community.png'
        plot_community(sample_graph, sample_communities, str(output_path))

        assert output_path.exists(), "社区结构图文件应该被创建"


class TestPlotTemporalHeatmap:
    """测试 plot_temporal_heatmap 函数"""

    def test_plot_temporal_heatmap_creates_file(self, tmp_path):
        """测试时序热力图能够成功创建"""
        # 创建示例时序数据
        df = pd.DataFrame({
            'patient_id': ['P1', 'P2', 'P3', 'P4'],
            'from_dept': ['内科', '外科', '内科', '儿科'],
            'to_dept': ['外科', '内科', '儿科', '妇产科'],
            'transfer_time': ['2024-01-01', '2024-01-02', '2024-01-01', '2024-01-03']
        })
        output_path = tmp_path / 'temporal_heatmap.png'
        plot_temporal_heatmap(df, str(output_path))

        assert output_path.exists(), "时序热力图文件应该被创建"


class TestSaveFigures:
    """测试 save_figures 函数"""

    def test_save_figures_default_format(self, sample_graph, sample_centrality_df, tmp_path):
        """测试默认 PNG 格式保存"""
        output_dir = tmp_path / 'output'
        output_dir.mkdir()

        result = save_figures(sample_centrality_df, sample_graph, str(output_dir))

        assert 'topology_png' in result, "应该包含 topology_png 键"
        assert Path(result['topology_png']).exists(), "拓扑图 PNG 应该存在"
        assert 'niche_scatter_png' in result, "应该包含 niche_scatter_png 键"
        assert Path(result['niche_scatter_png']).exists(), "散点图 PNG 应该存在"

    def test_save_figures_multiple_formats(self, sample_graph, sample_centrality_df, tmp_path):
        """测试多格式保存"""
        output_dir = tmp_path / 'output'
        output_dir.mkdir()

        result = save_figures(sample_centrality_df, sample_graph, str(output_dir), formats=['png'])

        assert len(result) > 0, "应该返回输出文件路径"


class TestGenerateTopologyJson:
    """测试 generate_topology_json 函数"""

    def test_generate_topology_json_basic(self, sample_graph, sample_centrality_df):
        """测试基本 JSON 生成"""
        result = generate_topology_json(sample_graph, sample_centrality_df)

        assert 'nodes' in result, "结果应该包含 nodes"
        assert 'edges' in result, "结果应该包含 edges"
        assert 'metadata' in result, "结果应该包含 metadata"
        assert len(result['nodes']) == sample_graph.number_of_nodes(), "节点数量应该匹配"
        assert len(result['edges']) == sample_graph.number_of_edges(), "边数量应该匹配"

    def test_generate_topology_json_node_fields(self, sample_graph, sample_centrality_df):
        """测试节点包含所有必需字段"""
        result = generate_topology_json(sample_graph, sample_centrality_df)

        for node in result['nodes']:
            assert 'id' in node, "节点应该包含 id"
            assert 'label' in node, "节点应该包含 label"
            assert 'niche' in node, "节点应该包含 niche"
            assert 'color' in node, "节点应该包含 color"
            assert 'size' in node, "节点应该包含 size"
            assert 'flow' in node, "节点应该包含 flow"
            assert 'in_degree' in node, "节点应该包含 in_degree"
            assert 'out_degree' in node, "节点应该包含 out_degree"

    def test_generate_topology_json_with_communities(self, sample_graph, sample_centrality_df, sample_communities):
        """测试带社区信息的 JSON 生成"""
        result = generate_topology_json(sample_graph, sample_centrality_df, communities=sample_communities)

        assert 'metadata' in result
        assert result['metadata']['num_nodes'] == sample_graph.number_of_nodes()

    def test_generate_topology_json_edge_fields(self, sample_graph, sample_centrality_df):
        """测试边包含所有必需字段"""
        result = generate_topology_json(sample_graph, sample_centrality_df)

        for edge in result['edges']:
            assert 'source' in edge, "边应该包含 source"
            assert 'target' in edge, "边应该包含 target"
            assert 'weight' in edge, "边应该包含 weight"
            assert 'width' in edge, "边应该包含 width"

    def test_generate_topology_json_metadata(self, sample_graph, sample_centrality_df):
        """测试 metadata 包含正确的网络统计"""
        result = generate_topology_json(sample_graph, sample_centrality_df)

        assert result['metadata']['num_nodes'] == sample_graph.number_of_nodes()
        assert result['metadata']['num_edges'] == sample_graph.number_of_edges()
        assert 'network_density' in result['metadata']

    def test_generate_topology_json_empty_graph(self):
        """测试空图的 JSON 生成"""
        G = nx.DiGraph()
        empty_df = pd.DataFrame(columns=['department', 'in_degree', 'out_degree',
                                          'betweenness_centrality', 'pagerank', 'ecological_niche'])
        result = generate_topology_json(G, empty_df)

        assert result['nodes'] == []
        assert result['edges'] == []
        assert result['metadata']['num_nodes'] == 0
        assert result['metadata']['num_edges'] == 0


class TestNicheColors:
    """测试生态位颜色映射"""

    def test_niche_colors_contains_all_types(self):
        """测试颜色映射包含所有生态位类型"""
        expected_niches = {'顶级捕食者', '濒危物种', '桥梁科室', '普通科室'}
        assert set(NICHE_COLORS.keys()) == expected_niches

    def test_niche_colors_are_hex(self):
        """测试所有颜色都是有效的 HEX 格式"""
        for niche, color in NICHE_COLORS.items():
            assert color.startswith('#'), f"{niche} 的颜色应该是 HEX 格式"
            assert len(color) == 7, f"{niche} 的颜色应该是 7 位 HEX"
