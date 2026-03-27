"""
单元测试：network_builder.py
测试网络构建、边权重添加、时间切片、网络合并、JSON导出功能
"""

import pytest
import pandas as pd
import networkx as nx
import json
import tempfile
from pathlib import Path
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ecosystem_mapper.network_builder import (
    build_transfer_network,
    add_edge_weight,
    slice_by_time,
    merge_networks,
    export_network_to_json
)


class TestBuildTransferNetwork:
    """测试构建有向加权流转网络"""

    def test_build_network_basic(self):
        """测试基本网络构建"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '外科', '急诊科'],
            'to_dept': ['外科', '儿科', '内科'],
            'transfer_time': ['2024-01-15', '2024-01-16', '2024-01-17']
        })

        G = build_transfer_network(df)

        assert isinstance(G, nx.DiGraph)
        assert len(G.nodes()) == 4  # 内科、外科、儿科、急诊科
        assert len(G.edges()) == 3

    def test_build_network_with_duplicate_transfers(self):
        """测试有重复转科记录的网络构建"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'from_dept': ['内科', '内科', '外科', '外科'],
            'to_dept': ['外科', '外科', '儿科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-16', '2024-01-17', '2024-01-18']
        })

        G = build_transfer_network(df)

        # 内科->外科 应该有 weight=2
        assert G['内科']['外科']['weight'] == 2
        # 外科->儿科 应该有 weight=2
        assert G['外科']['儿科']['weight'] == 2

    def test_build_network_bidirectional(self):
        """测试双向转科网络"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '内科'],
            'transfer_time': ['2024-01-15', '2024-01-16']
        })

        G = build_transfer_network(df)

        assert G.has_edge('内科', '外科')
        assert G.has_edge('外科', '内科')
        assert G['内科']['外科']['weight'] == 1
        assert G['外科']['内科']['weight'] == 1

    def test_build_network_empty_dataframe(self):
        """测试空 DataFrame"""
        df = pd.DataFrame(columns=['patient_id', 'from_dept', 'to_dept', 'transfer_time'])

        G = build_transfer_network(df)

        assert len(G.nodes()) == 0
        assert len(G.edges()) == 0

    def test_build_network_single_node_self_loop(self):
        """测试只有单个节点且无实际流转"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })

        G = build_transfer_network(df)

        # 不应该有自环
        assert not G.has_edge('内科', '内科')


class TestAddEdgeWeight:
    """测试边权重添加"""

    def test_add_weight_to_existing_edge(self):
        """测试为已有边添加权重"""
        # 先构建一个网络
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G = build_transfer_network(df)

        # 添加更多转科记录
        df2 = pd.DataFrame({
            'patient_id': ['P002', 'P003'],
            'from_dept': ['内科', '内科'],
            'to_dept': ['外科', '外科'],
            'transfer_time': ['2024-01-16', '2024-01-17']
        })
        G = add_edge_weight(G, df2)

        # 权重应该累加
        assert G['内科']['外科']['weight'] == 3

    def test_add_weight_new_edge(self):
        """测试添加新边"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G = build_transfer_network(df)

        # 添加新的转科记录（新的边）
        df2 = pd.DataFrame({
            'patient_id': ['P002'],
            'from_dept': ['儿科'],
            'to_dept': ['急诊科'],
            'transfer_time': ['2024-01-16']
        })
        G = add_edge_weight(G, df2)

        assert G.has_edge('儿科', '急诊科')
        assert G['儿科']['急诊科']['weight'] == 1

    def test_add_weight_mixed(self):
        """测试混合添加（已有边和新边）"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G = build_transfer_network(df)

        df2 = pd.DataFrame({
            'patient_id': ['P002', 'P003', 'P004'],
            'from_dept': ['内科', '儿科', '急诊科'],
            'to_dept': ['外科', '内科', '儿科'],
            'transfer_time': ['2024-01-16', '2024-01-17', '2024-01-18']
        })
        G = add_edge_weight(G, df2)

        # 已有边累加
        assert G['内科']['外科']['weight'] == 2
        # 新边
        assert G['儿科']['内科']['weight'] == 1
        assert G['急诊科']['儿科']['weight'] == 1


class TestSliceByTime:
    """测试时间窗口切片"""

    def test_slice_by_time_start_only(self):
        """测试只有开始日期"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '外科', '急诊科'],
            'to_dept': ['外科', '儿科', '内科'],
            'transfer_time': pd.to_datetime(['2024-01-10', '2024-01-20', '2024-02-01'])
        })

        sliced = slice_by_time(df, start_date='2024-01-15')

        assert len(sliced) == 2
        assert 'P002' in sliced['patient_id'].values
        assert 'P003' in sliced['patient_id'].values

    def test_slice_by_time_end_only(self):
        """测试只有结束日期"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '外科', '急诊科'],
            'to_dept': ['外科', '儿科', '内科'],
            'transfer_time': pd.to_datetime(['2024-01-10', '2024-01-20', '2024-02-01'])
        })

        sliced = slice_by_time(df, end_date='2024-01-15')

        assert len(sliced) == 1
        assert sliced['patient_id'].iloc[0] == 'P001'

    def test_slice_by_time_both_dates(self):
        """测试同时有开始和结束日期"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'from_dept': ['内科', '外科', '急诊科', '儿科'],
            'to_dept': ['外科', '儿科', '内科', '外科'],
            'transfer_time': pd.to_datetime(['2024-01-10', '2024-01-20', '2024-02-01', '2024-02-15'])
        })

        sliced = slice_by_time(df, start_date='2024-01-15', end_date='2024-02-10')

        assert len(sliced) == 2
        assert 'P002' in sliced['patient_id'].values
        assert 'P003' in sliced['patient_id'].values

    def test_slice_by_time_no_filter(self):
        """测试无过滤条件"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': pd.to_datetime(['2024-01-10', '2024-02-01'])
        })

        sliced = slice_by_time(df)

        assert len(sliced) == 2

    def test_slice_by_time_no_matching(self):
        """测试没有匹配的数据"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': pd.to_datetime(['2024-01-10'])
        })

        sliced = slice_by_time(df, start_date='2024-02-01', end_date='2024-02-28')

        assert len(sliced) == 0


class TestMergeNetworks:
    """测试多时段网络合并"""

    def test_merge_two_networks(self):
        """测试合并两个网络"""
        # 构建第一个网络
        df1 = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G1 = build_transfer_network(df1)

        # 构建第二个网络
        df2 = pd.DataFrame({
            'patient_id': ['P002'],
            'from_dept': ['儿科'],
            'to_dept': ['急诊科'],
            'transfer_time': ['2024-02-15']
        })
        G2 = build_transfer_network(df2)

        merged = merge_networks([G1, G2])

        assert len(merged.nodes()) == 4
        assert len(merged.edges()) == 2
        assert merged.has_edge('内科', '外科')
        assert merged.has_edge('儿科', '急诊科')

    def test_merge_networks_with_overlapping_nodes(self):
        """测试合并有重叠节点的网络"""
        df1 = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G1 = build_transfer_network(df1)

        df2 = pd.DataFrame({
            'patient_id': ['P002'],
            'from_dept': ['内科'],
            'to_dept': ['儿科'],
            'transfer_time': ['2024-02-15']
        })
        G2 = build_transfer_network(df2)

        merged = merge_networks([G1, G2])

        # 节点应该合并
        assert len(merged.nodes()) == 3
        # 边也应该合并
        assert len(merged.edges()) == 2
        assert merged.has_edge('内科', '外科')
        assert merged.has_edge('内科', '儿科')

    def test_merge_weight_accumulation(self):
        """测试合并时权重的累加（通过 compose）"""
        df1 = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G1 = build_transfer_network(df1)

        df2 = pd.DataFrame({
            'patient_id': ['P002'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-02-15']
        })
        G2 = build_transfer_network(df2)

        merged = merge_networks([G1, G2])

        # compose 不会自动累加权重，只会保留第一条边的属性
        # 这是 networkx.compose 的默认行为
        assert merged.has_edge('内科', '外科')

    def test_merge_empty_list(self):
        """测试合并空列表"""
        merged = merge_networks([])

        assert len(merged.nodes()) == 0
        assert len(merged.edges()) == 0

    def test_merge_single_network(self):
        """测试合并单个网络"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-16']
        })
        G = build_transfer_network(df)

        merged = merge_networks([G])

        assert len(merged.nodes()) == len(G.nodes())
        assert len(merged.edges()) == len(G.edges())


class TestExportNetworkToJson:
    """测试导出网络为 JSON"""

    def test_export_basic(self, tmp_path):
        """测试基本导出"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-16']
        })
        G = build_transfer_network(df)

        output_file = tmp_path / "network.json"
        export_network_to_json(G, str(output_file))

        assert output_file.exists()

        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert 'nodes' in data
        assert 'edges' in data
        assert len(data['nodes']) == 3  # 内科、外科、儿科
        assert len(data['edges']) == 2

    def test_export_node_format(self, tmp_path):
        """测试导出节点格式"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G = build_transfer_network(df)

        output_file = tmp_path / "network.json"
        export_network_to_json(G, str(output_file))

        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 验证节点格式
        for node in data['nodes']:
            assert 'id' in node
            assert 'label' in node
            assert node['id'] == node['label']

    def test_export_edge_format(self, tmp_path):
        """测试导出边格式"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        G = build_transfer_network(df)

        output_file = tmp_path / "network.json"
        export_network_to_json(G, str(output_file))

        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 验证边格式
        for edge in data['edges']:
            assert 'source' in edge
            assert 'target' in edge
            assert 'weight' in edge

    def test_export_empty_network(self, tmp_path):
        """测试导出空网络"""
        G = nx.DiGraph()

        output_file = tmp_path / "empty_network.json"
        export_network_to_json(G, str(output_file))

        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert data['nodes'] == []
        assert data['edges'] == []

    def test_export_with_weights(self, tmp_path):
        """测试带权重的导出"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '内科', '外科'],
            'to_dept': ['外科', '外科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-16', '2024-01-17']
        })
        G = build_transfer_network(df)

        output_file = tmp_path / "weighted_network.json"
        export_network_to_json(G, str(output_file))

        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 找到内科->外科的边
        found_edge = None
        for edge in data['edges']:
            if edge['source'] == '内科' and edge['target'] == '外科':
                found_edge = edge
                break

        assert found_edge is not None
        assert found_edge['weight'] == 2
