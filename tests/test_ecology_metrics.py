"""
单元测试 - ecology_metrics.py
测试生态指标计算模块：入度/出度、中介中心性、PageRank、模块度等
"""

import pytest
import networkx as nx
import pandas as pd
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ecosystem_mapper.ecology_metrics import (
    calculate_centrality,
    detect_communities,
    calculate_network_metrics,
    classify_ecological_niche,
    calculate_temporal_change,
    compare_temporal_changes
)


class TestCalculateCentrality:
    """测试 calculate_centrality() 函数"""

    def test_basic_metrics(self):
        """测试基本中心性指标计算"""
        G = nx.DiGraph()
        G.add_edge('内科', '外科', weight=10)
        G.add_edge('内科', '心内科', weight=5)
        G.add_edge('急诊科', '内科', weight=8)
        G.add_edge('外科', '重症医学科', weight=3)

        result = calculate_centrality(G)

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 5  # 5个节点
        assert set(result.columns) == {'department', 'in_degree', 'out_degree', 'betweenness_centrality', 'pagerank'}

        # 验证入度和出度（带权重）
        内科_row = result[result['department'] == '内科'].iloc[0]
        assert 内科_row['in_degree'] == 8  # 从急诊科流入 weight=8
        assert 内科_row['out_degree'] == 15  # 流出到外科(10)+心内科(5)

        # 验证外科
        外科_row = result[result['department'] == '外科'].iloc[0]
        assert 外科_row['in_degree'] == 10  # 从内科流入 weight=10
        assert 外科_row['out_degree'] == 3  # 流到重症医学科 weight=3

    def test_empty_graph(self):
        """测试空图"""
        G = nx.DiGraph()
        result = calculate_centrality(G)

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0

    def test_single_node_no_edges(self):
        """测试单节点无边的图"""
        G = nx.DiGraph()
        G.add_node('独立科室')

        result = calculate_centrality(G)

        assert len(result) == 1
        row = result.iloc[0]
        assert row['department'] == '独立科室'
        assert row['in_degree'] == 0
        assert row['out_degree'] == 0
        assert row['betweenness_centrality'] == 0
        assert row['pagerank'] == pytest.approx(1.0 / G.number_of_nodes())

    def test_weighted_edges(self):
        """测试带权重边"""
        G = nx.DiGraph()
        # networkx DiGraph 对于重复边会使用最后一个权重，不会累加
        # 这里我们添加两条不同的边来测试
        G.add_edge('A', 'B', weight=100)
        G.add_edge('A', 'C', weight=50)

        result = calculate_centrality(G)
        a_row = result[result['department'] == 'A'].iloc[0]

        # A的出度应该是 100+50=150
        assert a_row['out_degree'] == 150

    def test_isolated_nodes(self):
        """测试孤立节点"""
        G = nx.DiGraph()
        G.add_edge('内科', '外科', weight=5)
        G.add_node('孤立科室')  # 孤立节点

        result = calculate_centrality(G)

        assert len(result) == 3
        isolated_row = result[result['department'] == '孤立科室'].iloc[0]
        assert isolated_row['in_degree'] == 0
        assert isolated_row['out_degree'] == 0


class TestDetectCommunities:
    """测试 detect_communities() 函数"""

    def test_basic_community_detection(self):
        """测试基本社区发现"""
        G = nx.DiGraph()
        # 群落1: 内科-心内科-急诊科
        G.add_edge('内科', '心内科', weight=10)
        G.add_edge('心内科', '急诊科', weight=8)
        G.add_edge('急诊科', '内科', weight=5)
        # 群落2: 外科-手术室-麻醉科
        G.add_edge('外科', '手术室', weight=10)
        G.add_edge('手术室', '麻醉科', weight=8)

        communities = detect_communities(G)

        assert isinstance(communities, dict)
        # 应该发现2个社区
        assert len(communities) >= 2

        # 验证内科和心内科在同一社区
        内科_社区 = None
        心内科_社区 = None
        for community_id, members in communities.items():
            if '内科' in members:
                内科_社区 = community_id
            if '心内科' in members:
                心内科_社区 = community_id

        assert 内科_社区 is not None
        assert 内科_社区 == 心内科_社区  # 应该在同一社区

        # 外科和手术室应该在同一社区（不同群落）
        外科_社区 = None
        手术室_社区 = None
        for community_id, members in communities.items():
            if '外科' in members:
                外科_社区 = community_id
            if '手术室' in members:
                手术室_社区 = community_id

        assert 外科_社区 is not None
        assert 外科_社区 == 手术室_社区

    def test_single_community(self):
        """测试全连通图形成单一社区"""
        G = nx.DiGraph()
        G.add_edge('A', 'B', weight=5)
        G.add_edge('B', 'C', weight=5)
        G.add_edge('C', 'A', weight=5)

        communities = detect_communities(G)

        # 全连通图应该形成一个社区
        assert len(communities) >= 1
        all_nodes = set()
        for members in communities.values():
            all_nodes.update(members)
        assert all_nodes == {'A', 'B', 'C'}

    def test_empty_graph(self):
        """测试空图"""
        G = nx.DiGraph()
        communities = detect_communities(G)

        assert isinstance(communities, dict)
        assert len(communities) == 0

    def test_disconnected_graph(self):
        """测试非连通图"""
        G = nx.DiGraph()
        # 群落1
        G.add_edge('A', 'B', weight=5)
        # 群落2（断开）
        G.add_edge('C', 'D', weight=5)

        communities = detect_communities(G)

        # 应该发现2个独立的社区
        assert len(communities) == 2


class TestCalculateNetworkMetrics:
    """测试 calculate_network_metrics() 函数"""

    def test_basic_network_metrics(self):
        """测试基本网络指标（需要强连通图才能计算平均路径长度）"""
        G = nx.DiGraph()
        # 添加反向边使其强连通
        G.add_edge('内科', '外科', weight=5)
        G.add_edge('外科', '内科', weight=5)  # 反向边
        G.add_edge('外科', '重症医学科', weight=3)
        G.add_edge('重症医学科', '外科', weight=3)  # 反向边
        G.add_edge('内科', '心内科', weight=2)
        G.add_edge('心内科', '内科', weight=2)  # 反向边

        metrics = calculate_network_metrics(G)

        assert isinstance(metrics, dict)
        assert 'density' in metrics
        assert 'num_nodes' in metrics
        assert 'num_edges' in metrics
        assert 'avg_path_length' in metrics
        assert 'avg_clustering' in metrics

        assert metrics['num_nodes'] == 4
        assert metrics['num_edges'] == 6

    def test_density_calculation(self):
        """测试网络密度计算"""
        # 完全有向图: n个节点，n*(n-1)条边
        G = nx.DiGraph()
        for i in range(3):
            for j in range(3):
                if i != j:
                    G.add_edge(i, j, weight=1)

        metrics = calculate_network_metrics(G)

        # 3个节点的完全有向图密度为1.0
        assert metrics['density'] == 1.0

    def test_empty_graph_metrics(self):
        """测试空图指标（空图无法计算连通性，会返回inf）"""
        G = nx.DiGraph()
        metrics = calculate_network_metrics(G)

        assert metrics['num_nodes'] == 0
        assert metrics['num_edges'] == 0
        assert metrics['density'] == 0
        # 空图的平均路径长度是inf（无法计算）
        assert metrics['avg_path_length'] == float('inf')

    def test_disconnected_graph(self):
        """测试非连通图（平均路径长度为inf）"""
        G = nx.DiGraph()
        G.add_edge('A', 'B', weight=5)
        G.add_edge('C', 'D', weight=5)  # 断开连接

        metrics = calculate_network_metrics(G)

        # 注意：这里检查的是弱连通，如果弱连通则计算路径长度
        # 如果不是弱连通，图不连通时 avg_path_length 返回 None（无法计算）
        if nx.is_weakly_connected(G):
            assert metrics['avg_path_length'] is not None
        else:
            assert metrics['avg_path_length'] is None
        assert metrics['num_nodes'] == 4
        assert metrics['num_edges'] == 2

    def test_connected_graph_average_path(self):
        """测试连通图的平均路径长度（强连通）"""
        G = nx.DiGraph()
        # 三角形但需要双向边才能强连通
        G.add_edge('A', 'B', weight=1)
        G.add_edge('B', 'A', weight=1)
        G.add_edge('B', 'C', weight=1)
        G.add_edge('C', 'B', weight=1)
        G.add_edge('A', 'C', weight=1)
        G.add_edge('C', 'A', weight=1)

        metrics = calculate_network_metrics(G)

        assert metrics['avg_path_length'] != float('inf')
        assert metrics['avg_path_length'] > 0


class TestClassifyEcologicalNiche:
    """测试 classify_ecological_niche() 函数"""

    def test_top_predator_classification(self):
        """测试顶级捕食者分类（出度高）"""
        G = nx.DiGraph()
        G.add_edge('内科', '外科', weight=100)
        G.add_edge('内科', '心内科', weight=100)
        G.add_edge('内科', '急诊科', weight=100)
        # 内科流出多，流入少 -> 顶级捕食者

        centrality_df = calculate_centrality(G)
        result = classify_ecological_niche(G, centrality_df.copy())

        内科_row = result[result['department'] == '内科'].iloc[0]
        assert 内科_row['ecological_niche'] == '顶级捕食者'

    def test_endangered_species_classification(self):
        """测试濒危物种分类（入度高）"""
        G = nx.DiGraph()
        G.add_edge('外科', '重症医学科', weight=100)
        G.add_edge('心内科', '重症医学科', weight=100)
        G.add_edge('急诊科', '重症医学科', weight=100)
        # 重症医学科流入多，流出少 -> 濒危物种

        centrality_df = calculate_centrality(G)
        result = classify_ecological_niche(G, centrality_df.copy())

        重症_row = result[result['department'] == '重症医学科'].iloc[0]
        assert 重症_row['ecological_niche'] == '濒危物种'

    def test_bridge_department_classification(self):
        """测试桥梁科室分类（中介中心性高）"""
        G = nx.DiGraph()
        G.add_edge('A', 'C', weight=1)
        G.add_edge('B', 'C', weight=1)
        G.add_edge('C', 'D', weight=1)
        G.add_edge('C', 'E', weight=1)
        # C是桥梁科室，连接两个群落

        centrality_df = calculate_centrality(G)
        result = classify_ecological_niche(G, centrality_df.copy())

        c_row = result[result['department'] == 'C'].iloc[0]
        assert c_row['ecological_niche'] == '桥梁科室'

    def test_normal_department_classification(self):
        """测试普通科室分类"""
        G = nx.DiGraph()
        # A是普通流转节点，出入度比例适中
        G.add_edge('A', 'B', weight=5)
        G.add_edge('B', 'A', weight=5)
        G.add_edge('B', 'C', weight=5)
        G.add_edge('C', 'B', weight=5)

        centrality_df = calculate_centrality(G)
        result = classify_ecological_niche(G, centrality_df.copy())

        # B的流转相对平衡，不满足顶级捕食者(出度>70%)或濒危物种(入度>70%)条件
        b_row = result[result['department'] == 'B'].iloc[0]
        assert b_row['ecological_niche'] in ['普通科室', '桥梁科室']

    def test_isolated_department(self):
        """测试孤立科室（无流转）"""
        G = nx.DiGraph()
        G.add_node('独立科室')
        G.add_edge('A', 'B', weight=5)

        centrality_df = calculate_centrality(G)
        result = classify_ecological_niche(G, centrality_df.copy())

        独立_row = result[result['department'] == '独立科室'].iloc[0]
        assert 独立_row['ecological_niche'] == '普通科室'


class TestCalculateTemporalChange:
    """测试 calculate_temporal_change() 函数"""

    def test_basic_temporal_change(self):
        """测试基本时段变化计算"""
        # 第一时段
        G_before = nx.DiGraph()
        G_before.add_edge('内科', '外科', weight=10)
        G_before.add_edge('内科', '心内科', weight=5)

        # 第二时段（增加了一条边）
        G_after = nx.DiGraph()
        G_after.add_edge('内科', '外科', weight=10)
        G_after.add_edge('内科', '心内科', weight=5)
        G_after.add_edge('急诊科', '内科', weight=8)  # 新增

        changes = calculate_temporal_change(G_before, G_after)

        assert isinstance(changes, dict)
        assert '内科' in changes
        assert '外科' in changes
        assert '心内科' in changes
        assert '急诊科' in changes

        # 内科：出度不变，入度增加
        assert changes['内科']['in_degree_change'] == 8  # 新增8的入边
        assert changes['内科']['out_degree_change'] == 0

        # 急诊科：新增节点
        assert changes['急诊科']['in_degree_change'] == 0
        assert changes['急诊科']['out_degree_change'] == 8  # 8的出边

    def test_degree_decrease(self):
        """测试流转量减少"""
        # networkx DiGraph对于重复边会覆盖，而不是累加
        # 所以我们需要用不同的边来测试减少
        G_before = nx.DiGraph()
        G_before.add_edge('内科', '外科', weight=10)
        G_before.add_edge('内科', '心内科', weight=5)  # 总共15

        G_after = nx.DiGraph()
        G_after.add_edge('内科', '外科', weight=10)
        # 心内科的边消失了

        changes = calculate_temporal_change(G_before, G_after)

        assert changes['内科']['out_degree_change'] == -5  # 减少了5
        assert changes['外科']['in_degree_change'] == 0  # 外科的流入没变
        assert changes['心内科']['in_degree_change'] == -5  # 心内科流入减少

    def test_empty_before_graph(self):
        """测试第一时段为空图"""
        G_before = nx.DiGraph()
        G_after = nx.DiGraph()
        G_after.add_edge('内科', '外科', weight=10)

        changes = calculate_temporal_change(G_before, G_after)

        assert changes['内科']['out_degree_change'] == 10
        assert changes['外科']['in_degree_change'] == 10

    def test_both_empty_graphs(self):
        """测试两个时段都为空"""
        G_before = nx.DiGraph()
        G_after = nx.DiGraph()

        changes = calculate_temporal_change(G_before, G_after)

        assert isinstance(changes, dict)
        assert len(changes) == 0


class TestEcologyMetricsIntegration:
    """集成测试：完整生态指标计算流程"""

    def test_full_analysis_pipeline(self):
        """测试完整分析流程"""
        # 构建一个强连通的网络以避免平均路径长度问题
        G = nx.DiGraph()
        edges = [
            ('内科', '外科', 50),
            ('外科', '内科', 30),  # 添加反向边使图强连通
            ('内科', '心内科', 30),
            ('心内科', '内科', 20),  # 添加反向边
            ('急诊科', '内科', 40),
            ('内科', '急诊科', 10),  # 添加反向边
            ('外科', '重症医学科', 20),
            ('重症医学科', '外科', 15),  # 添加反向边
            ('心内科', '重症医学科', 10),
            ('重症医学科', '心内科', 5),  # 添加反向边
            ('儿科', '内科', 15),
            ('内科', '儿科', 5),  # 添加反向边
        ]
        for src, dst, weight in edges:
            G.add_edge(src, dst, weight=weight)

        # 计算中心性
        centrality_df = calculate_centrality(G)
        assert len(centrality_df) == G.number_of_nodes()

        # 社区发现
        communities = detect_communities(G)
        assert len(communities) >= 1

        # 网络指标
        network_metrics = calculate_network_metrics(G)
        assert network_metrics['num_nodes'] == G.number_of_nodes()
        assert network_metrics['num_edges'] == G.number_of_edges()

        # 生态位分类
        classified_df = classify_ecological_niche(G, centrality_df)
        assert 'ecological_niche' in classified_df.columns

        # 验证顶级捕食者（出度高）
        top_predators = classified_df[classified_df['ecological_niche'] == '顶级捕食者']
        if len(top_predators) > 0:
            assert all(top_predators['out_degree'] > 0)

        # 验证濒危物种（入度高）
        endangered = classified_df[classified_df['ecological_niche'] == '濒危物种']
        if len(endangered) > 0:
            assert all(endangered['in_degree'] > 0)

    def test_unbalanced_flow_classification(self):
        """测试极端不平衡流转分类"""
        G = nx.DiGraph()
        # 超级捕食者：只出不进
        G.add_edge('内科', '外科', weight=100)
        G.add_edge('内科', '心内科', weight=100)
        G.add_edge('内科', '急诊科', weight=100)
        # 普通接收站：只进不出
        G.add_edge('外科', '太平间', weight=50)
        G.add_edge('心内科', '太平间', weight=30)

        centrality_df = calculate_centrality(G)
        classified_df = classify_ecological_niche(G, centrality_df)

        内科_row = classified_df[classified_df['department'] == '内科'].iloc[0]
        assert 内科_row['ecological_niche'] == '顶级捕食者'

        太平间_row = classified_df[classified_df['department'] == '太平间'].iloc[0]
        assert 太平间_row['ecological_niche'] == '濒危物种'


class TestCompareTemporalChanges:
    """测试 compare_temporal_changes() 函数"""

    def test_basic_comparison(self):
        """测试基本时段对比"""
        # Q1 网络
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=10)
        G_q1.add_edge('内科', '心内科', weight=5)
        G_q1.add_edge('急诊科', '内科', weight=8)

        # Q2 网络（增加了流转）
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=15)  # 增加
        G_q2.add_edge('内科', '心内科', weight=5)
        G_q2.add_edge('急诊科', '内科', weight=12)  # 增加
        G_q2.add_edge('外科', '重症医学科', weight=6)  # 新增边

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        assert isinstance(result, dict)
        assert 'department_comparison' in result
        assert 'summary' in result
        assert 'network_comparison' in result

        # 验证摘要
        summary = result['summary']
        assert summary['total_departments'] == 5  # 内科、外科、心内科、急诊科、重症医学科
        assert summary['departments_in_both'] >= 3  # 至少3个科室在Q1有流转

    def test_detect_surge_department(self):
        """测试识别突然变活跃的科室"""
        # Q1：内科只有少量流出
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=5)

        # Q2：内科突然大量流出（变活跃）
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=50)
        G_q2.add_edge('内科', '心内科', weight=30)
        G_q2.add_edge('内科', '急诊科', weight=20)

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        summary = result['summary']
        # 内科应该被识别为突然变活跃
        assert summary['departments_surge'] >= 1

    def test_detect_decline_department(self):
        """测试识别突然沉寂的科室"""
        # Q1：外科大量流入
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=50)
        G_q1.add_edge('心内科', '外科', weight=30)

        # Q2：外科流转量大幅减少（沉寂）
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=5)

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        summary = result['summary']
        # 外科应该被识别为突然沉寂
        assert summary['departments_decline'] >= 1

    def test_niche_change_detection(self):
        """测试生态位变化检测"""
        # Q1：内科是普通科室
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=5)
        G_q1.add_edge('心内科', '内科', weight=5)

        # Q2：内科变成顶级捕食者（出度占比>70%）
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=100)
        G_q2.add_edge('内科', '心内科', weight=80)
        G_q2.add_edge('内科', '急诊科', weight=50)

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        summary = result['summary']
        # 内科的生态位应该发生变化
        assert summary['departments_niche_changed'] >= 1

    def test_network_comparison(self):
        """测试网络整体变化"""
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=10)
        G_q1.add_edge('内科', '心内科', weight=5)

        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=15)
        G_q2.add_edge('内科', '心内科', weight=10)
        G_q2.add_edge('急诊科', '内科', weight=8)
        G_q2.add_edge('外科', '重症医学科', weight=6)

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        network_comparison = result['network_comparison']
        assert 'density_change' in network_comparison
        assert 'nodes_change' in network_comparison
        assert 'edges_change' in network_comparison

        # 验证节点和边的变化
        assert network_comparison['nodes_change'] == 2  # 增加了急诊科和重症医学科
        assert network_comparison['edges_change'] == 2  # 增加了2条边

    def test_empty_graph_comparison(self):
        """测试空图对比"""
        G_q1 = nx.DiGraph()
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=10)

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        assert isinstance(result, dict)
        assert len(result['department_comparison']) == 2  # 内科和外科

    def test_comparison_percentage_change(self):
        """测试变化百分比计算"""
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=10)

        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=20)  # 增加100%

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        # 找到外科的数据 - 外科是接收方，所以看in_degree变化
        dept_comparison = result['department_comparison']
        外科_data = [d for d in dept_comparison if d['department'] == '外科'][0]

        # 验证变化率 - 外科的入度从10增加到20（增加100%）
        assert 外科_data['in_degree_change'] == 10
        assert 外科_data['in_degree_pct'] == pytest.approx(100.0, rel=0.1)

    def test_max_surge_and_decline(self):
        """测试最大变化科室识别"""
        # Q1
        G_q1 = nx.DiGraph()
        G_q1.add_edge('内科', '外科', weight=5)
        G_q1.add_edge('心内科', '外科', weight=5)

        # Q2：外科变化最大（增加55），心内科只增加5
        G_q2 = nx.DiGraph()
        G_q2.add_edge('内科', '外科', weight=55)  # +50
        G_q2.add_edge('心内科', '外科', weight=10)  # +5

        centrality_q1 = calculate_centrality(G_q1)
        centrality_q1 = classify_ecological_niche(G_q1, centrality_q1)
        centrality_q2 = calculate_centrality(G_q2)
        centrality_q2 = classify_ecological_niche(G_q2, centrality_q2)

        result = compare_temporal_changes(G_q1, G_q2, centrality_q1, centrality_q2)

        summary = result['summary']
        assert summary['max_surge_dept'] == '外科'
        # 外科的 in_degree 从 10 (5+5) 增加到 65 (55+10)，变化55
        assert summary['max_surge_value'] == 55


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
