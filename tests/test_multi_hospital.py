"""
单元测试：多院区数据支持
测试 hospital_id 过滤和多院区网络构建功能
"""

import pytest
import pandas as pd
import tempfile
from pathlib import Path
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ecosystem_mapper.data_loader import (
    load_transfer_data,
    filter_by_hospital,
    get_available_hospitals
)
from ecosystem_mapper.network_builder import (
    build_transfer_network,
    build_hospital_networks,
    merge_hospital_networks
)


class TestFilterByHospital:
    """测试按院区过滤功能"""

    def test_filter_by_hospital_basic(self):
        """测试按院区过滤基本功能"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'from_dept': ['内科', '外科', '内科', '外科'],
            'to_dept': ['外科', '儿科', '心内科', '内科'],
            'transfer_time': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04'],
            'diagnosis': ['诊断1', '诊断2', '诊断3', '诊断4'],
            'hospital_id': ['hospital_a', 'hospital_a', 'hospital_b', 'hospital_b']
        })

        filtered = filter_by_hospital(df, 'hospital_a')
        assert len(filtered) == 2
        assert all(filtered['hospital_id'] == 'hospital_a')

    def test_filter_by_hospital_none(self):
        """测试不过滤（hospital_id=None）"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-01', '2024-01-02'],
            'diagnosis': ['诊断1', '诊断2'],
            'hospital_id': ['hospital_a', 'hospital_b']
        })

        filtered = filter_by_hospital(df, None)
        assert len(filtered) == 2

    def test_filter_by_hospital_no_column(self):
        """测试数据中没有 hospital_id 列"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-01', '2024-01-02'],
            'diagnosis': ['诊断1', '诊断2']
        })

        with pytest.raises(ValueError, match="数据中不包含 hospital_id 字段"):
            filter_by_hospital(df, 'hospital_a')

    def test_filter_by_hospital_not_found(self):
        """测试过滤不存在的院区"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-01', '2024-01-02'],
            'diagnosis': ['诊断1', '诊断2'],
            'hospital_id': ['hospital_a', 'hospital_a']
        })

        filtered = filter_by_hospital(df, 'hospital_c')
        assert len(filtered) == 0


class TestGetAvailableHospitals:
    """测试获取可用院区列表"""

    def test_get_available_hospitals_basic(self):
        """测试获取可用院区基本功能"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'hospital_id': ['hospital_a', 'hospital_a', 'hospital_b', 'hospital_b']
        })

        hospitals = get_available_hospitals(df)
        assert len(hospitals) == 2
        assert 'hospital_a' in hospitals
        assert 'hospital_b' in hospitals

    def test_get_available_hospitals_no_column(self):
        """测试数据中没有 hospital_id 列"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002']
        })

        hospitals = get_available_hospitals(df)
        assert len(hospitals) == 0

    def test_get_available_hospitals_with_none(self):
        """测试包含 None 值"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'hospital_id': ['hospital_a', None, 'hospital_b']
        })

        hospitals = get_available_hospitals(df)
        assert len(hospitals) == 2


class TestBuildHospitalNetworks:
    """测试多院区网络构建"""

    def test_build_hospital_networks_basic(self):
        """测试多院区网络构建基本功能"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'from_dept': ['内科', '外科', '内科', '外科'],
            'to_dept': ['外科', '儿科', '心内科', '内科'],
            'transfer_time': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04'],
            'diagnosis': ['诊断1', '诊断2', '诊断3', '诊断4'],
            'hospital_id': ['hospital_a', 'hospital_a', 'hospital_b', 'hospital_b']
        })

        networks = build_hospital_networks(df)

        assert len(networks) == 2
        assert 'hospital_a' in networks
        assert 'hospital_b' in networks

        # hospital_a: 内科 -> 外科 (1条), 外科 -> 儿科 (1条)
        # 节点: 内科, 外科, 儿科
        assert networks['hospital_a'].number_of_nodes() == 3
        assert networks['hospital_a'].number_of_edges() == 2

        # hospital_b: 内科 -> 心内科 (1条), 外科 -> 内科 (1条)
        # 节点: 内科, 心内科, 外科
        assert networks['hospital_b'].number_of_nodes() == 3
        assert networks['hospital_b'].number_of_edges() == 2

    def test_build_hospital_networks_no_hospital_id(self):
        """测试没有 hospital_id 列时的处理"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-01', '2024-01-02'],
            'diagnosis': ['诊断1', '诊断2']
        })

        networks = build_hospital_networks(df)

        assert 'default' in networks
        assert networks['default'].number_of_nodes() == 3
        assert networks['default'].number_of_edges() == 2

    def test_build_hospital_networks_single_hospital(self):
        """测试单一院区数据"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '外科', '儿科'],
            'to_dept': ['外科', '儿科', '内科'],
            'transfer_time': ['2024-01-01', '2024-01-02', '2024-01-03'],
            'diagnosis': ['诊断1', '诊断2', '诊断3'],
            'hospital_id': ['hospital_a', 'hospital_a', 'hospital_a']
        })

        networks = build_hospital_networks(df)

        assert len(networks) == 1
        assert 'hospital_a' in networks


class TestMergeHospitalNetworks:
    """测试合并多院区网络"""

    def test_merge_hospital_networks_basic(self):
        """测试合并多院区网络基本功能"""
        df_a = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-01', '2024-01-02'],
            'diagnosis': ['诊断1', '诊断2'],
            'hospital_id': ['hospital_a', 'hospital_a']
        })

        df_b = pd.DataFrame({
            'patient_id': ['P003', 'P004'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['心内科', '内科'],
            'transfer_time': ['2024-01-03', '2024-01-04'],
            'diagnosis': ['诊断3', '诊断4'],
            'hospital_id': ['hospital_b', 'hospital_b']
        })

        networks_a = build_hospital_networks(df_a)
        networks_b = build_hospital_networks(df_b)

        # 合并
        all_networks = {**networks_a, **networks_b}
        merged = merge_hospital_networks(all_networks)

        # 合并后应该包含所有节点
        assert merged.number_of_nodes() == 4  # 内科, 外科, 儿科, 心内科


class TestMultiHospitalIntegration:
    """多院区功能集成测试"""

    def test_load_and_filter_multi_hospital_data(self, tmp_path):
        """测试加载和过滤多院区数据"""
        # 创建测试 CSV 文件
        csv_content = """patient_id,from_dept,to_dept,transfer_time,diagnosis,hospital_id
P001,内科,外科,2024-01-01,d1,hospital_a
P002,外科,儿科,2024-01-02,d2,hospital_a
P003,内科,心内科,2024-01-03,d3,hospital_b
P004,心内科,内科,2024-01-04,d4,hospital_b
"""
        csv_file = tmp_path / "test_multi_hospital.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        # 加载数据
        df = load_transfer_data(str(csv_file))
        assert 'hospital_id' in df.columns

        # 获取可用院区
        hospitals = get_available_hospitals(df)
        assert len(hospitals) == 2

        # 过滤 hospital_a
        df_a = filter_by_hospital(df, 'hospital_a')
        assert len(df_a) == 2

        # 过滤 hospital_b
        df_b = filter_by_hospital(df, 'hospital_b')
        assert len(df_b) == 2

    def test_build_networks_per_hospital(self, tmp_path):
        """测试为每个院区分别构建网络"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time,diagnosis,hospital_id
P001,内科,外科,2024-01-01,d1,hospital_a
P002,外科,儿科,2024-01-02,d2,hospital_a
P003,内科,心内科,2024-01-03,d3,hospital_b
P004,心内科,内科,2024-01-04,d4,hospital_b
"""
        csv_file = tmp_path / "test_multi_hospital.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))
        networks = build_hospital_networks(df)

        assert len(networks) == 2
        assert networks['hospital_a'].number_of_edges() == 2
        assert networks['hospital_b'].number_of_edges() == 2
