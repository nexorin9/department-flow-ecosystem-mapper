"""
test_python_sdk.py - Python SDK 单元测试
测试 EcosystemAnalyzer 类的功能
"""

import pytest
import json
import pandas as pd
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from ecosystem_mapper.python_sdk import EcosystemAnalyzer


# 创建测试用的样本数据
@pytest.fixture
def sample_csv_file(tmp_path):
    """创建测试用的 CSV 文件"""
    csv_content = """patient_id,from_dept,to_dept,transfer_time,diagnosis
P001,急诊科,内科,2024-01-15 10:00:00,肺炎
P002,内科,心内科,2024-01-15 11:00:00,心脏病
P003,心内科,外科,2024-01-16 09:00:00,需要手术
P004,外科,重症医学科,2024-01-16 14:00:00,术后监护
P005,儿科,妇产科,2024-01-17 10:00:00,会诊
P006,急诊科,外科,2024-01-17 15:00:00,外伤
P007,内科,外科,2024-01-18 08:00:00,手术评估
P001,急诊科,心内科,2024-01-18 09:00:00,复查
"""
    csv_file = tmp_path / "test_transfer_data.csv"
    csv_file.write_text(csv_content, encoding='utf-8')
    return str(csv_file)


@pytest.fixture
def sample_dataframe():
    """创建测试用的 DataFrame"""
    return pd.DataFrame({
        'patient_id': ['P001', 'P002', 'P003', 'P004', 'P005', 'P006', 'P007', 'P008'],
        'from_dept': ['急诊科', '内科', '心内科', '外科', '儿科', '急诊科', '内科', '急诊科'],
        'to_dept': ['内科', '心内科', '外科', '重症医学科', '妇产科', '外科', '外科', '心内科'],
        'transfer_time': pd.to_datetime([
            '2024-01-15 10:00:00', '2024-01-15 11:00:00', '2024-01-16 09:00:00',
            '2024-01-16 14:00:00', '2024-01-17 10:00:00', '2024-01-17 15:00:00',
            '2024-01-18 08:00:00', '2024-01-18 09:00:00'
        ]),
        'diagnosis': ['肺炎', '心脏病', '需要手术', '术后监护', '会诊', '外伤', '手术评估', '复查']
    })


class TestEcosystemAnalyzerInit:
    """测试 EcosystemAnalyzer 初始化"""

    def test_init_creates_empty_analyzer(self):
        """测试初始化创建空分析器"""
        analyzer = EcosystemAnalyzer()
        assert analyzer.df is None
        assert analyzer.G is None
        assert analyzer.centrality_df is None
        assert analyzer.ecology_metrics is None
        assert analyzer.communities is None


class TestLoadData:
    """测试数据加载"""

    def test_load_data_from_csv(self, sample_csv_file):
        """测试从 CSV 文件加载数据"""
        analyzer = EcosystemAnalyzer()
        result = analyzer.load_data(sample_csv_file)

        assert result is analyzer  # 验证返回 self
        assert analyzer.df is not None
        assert len(analyzer.df) == 8
        assert 'from_dept' in analyzer.df.columns
        assert 'to_dept' in analyzer.df.columns

    def test_load_data_validates_required_columns(self, sample_csv_file):
        """测试数据验证检查必要字段"""
        analyzer = EcosystemAnalyzer()
        # CSV 有 patient_id, from_dept, to_dept, transfer_time, diagnosis
        analyzer.load_data(sample_csv_file)
        # 应该不抛出异常

    def test_load_data_chain_call(self, sample_csv_file):
        """测试链式调用加载"""
        analyzer = EcosystemAnalyzer()
        (analyzer
         .load_data(sample_csv_file)
         .build_network()
         .calculate_metrics())

        assert analyzer.G is not None
        assert analyzer.centrality_df is not None


class TestBuildNetwork:
    """测试网络构建"""

    def test_build_network_creates_digraph(self, sample_csv_file):
        """测试构建有向图"""
        import networkx as nx

        analyzer = EcosystemAnalyzer()
        analyzer.load_data(sample_csv_file)
        analyzer.build_network()

        assert analyzer.G is not None
        assert isinstance(analyzer.G, nx.DiGraph)
        assert analyzer.G.number_of_nodes() > 0
        assert analyzer.G.number_of_edges() > 0

    def test_build_network_without_loading_data_raises(self):
        """测试未加载数据时构建网络抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先调用 load_data"):
            analyzer.build_network()


class TestCalculateMetrics:
    """测试指标计算"""

    def test_calculate_metrics(self, sample_csv_file):
        """测试计算生态指标"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_data(sample_csv_file)
        analyzer.build_network()
        analyzer.calculate_metrics()

        assert analyzer.centrality_df is not None
        assert analyzer.ecology_metrics is not None
        assert analyzer.communities is not None
        assert 'department' in analyzer.centrality_df.columns
        assert 'in_degree' in analyzer.centrality_df.columns
        assert 'out_degree' in analyzer.centrality_df.columns
        assert 'ecological_niche' in analyzer.centrality_df.columns

    def test_calculate_metrics_without_network_raises(self):
        """测试未构建网络时计算指标抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先调用 build_network"):
            analyzer.calculate_metrics()


class TestLoadAndAnalyze:
    """测试一站式分析"""

    def test_load_and_analyze_returns_results(self, sample_csv_file):
        """测试一站式分析返回完整结果"""
        analyzer = EcosystemAnalyzer()
        results = analyzer.load_and_analyze(sample_csv_file)

        assert 'df' in results
        assert 'network' in results
        assert 'centrality' in results
        assert 'ecology_metrics' in results
        assert 'communities' in results
        assert 'topology_json' in results
        assert 'department_info' in results

    def test_load_and_analyze_network_metrics(self, sample_csv_file):
        """测试网络指标计算"""
        analyzer = EcosystemAnalyzer()
        results = analyzer.load_and_analyze(sample_csv_file)

        metrics = results['ecology_metrics']
        assert 'num_nodes' in metrics
        assert 'num_edges' in metrics
        assert 'density' in metrics
        assert metrics['num_nodes'] > 0

    def test_load_and_analyze_department_info(self, sample_csv_file):
        """测试科室详情"""
        analyzer = EcosystemAnalyzer()
        results = analyzer.load_and_analyze(sample_csv_file)

        dept_info = results['department_info']
        assert len(dept_info) > 0
        for dept, info in dept_info.items():
            assert 'in_degree' in info
            assert 'out_degree' in info
            assert 'ecological_niche' in info


class TestGetResults:
    """测试获取结果"""

    def test_get_results_after_analysis(self, sample_csv_file):
        """测试分析后获取结果"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        results = analyzer.get_results()
        assert results is not None
        assert isinstance(results, dict)

    def test_get_results_without_analysis_raises(self):
        """测试未分析时获取结果抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先执行分析"):
            analyzer.get_results()


class TestGenerateReport:
    """测试报告生成"""

    def test_generate_report_returns_dict(self, sample_csv_file):
        """测试生成报告返回字典"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        report = analyzer.generate_report()

        assert 'executive_summary' in report
        assert 'alerts' in report
        assert 'suggestions' in report
        assert isinstance(report['executive_summary'], str)
        assert isinstance(report['alerts'], list)
        assert isinstance(report['suggestions'], list)

    def test_generate_report_without_analysis_raises(self):
        """测试未分析时生成报告抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先执行分析"):
            analyzer.generate_report()


class TestSerialization:
    """测试序列化"""

    def test_to_json(self, sample_csv_file):
        """测试序列化为 JSON 字符串"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        json_str = analyzer.to_json()

        assert isinstance(json_str, str)
        data = json.loads(json_str)
        assert 'ecology_metrics' in data
        assert 'network' in data

    def test_to_json_with_raw_data(self, sample_csv_file):
        """测试包含原始数据的序列化"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        json_str = analyzer.to_json(include_raw_data=True)
        data = json.loads(json_str)

        assert 'raw_data' in data

    def test_from_json(self, sample_csv_file):
        """测试从 JSON 反序列化"""
        analyzer1 = EcosystemAnalyzer()
        analyzer1.load_and_analyze(sample_csv_file)
        json_str = analyzer1.to_json()

        analyzer2 = EcosystemAnalyzer.from_json(json_str)

        assert analyzer2.G is not None
        assert analyzer2.ecology_metrics is not None

    def test_save_and_load_json(self, sample_csv_file, tmp_path):
        """测试保存和加载 JSON 文件"""
        analyzer1 = EcosystemAnalyzer()
        analyzer1.load_and_analyze(sample_csv_file)

        json_file = tmp_path / "test_results.json"
        analyzer1.save_json(str(json_file))

        analyzer2 = EcosystemAnalyzer.load_json(str(json_file))

        assert analyzer2.G is not None
        assert analyzer2.ecology_metrics is not None
        assert analyzer2.ecology_metrics['num_nodes'] == analyzer1.ecology_metrics['num_nodes']


class TestGetTopologyJson:
    """测试获取拓扑图 JSON"""

    def test_get_topology_json(self, sample_csv_file):
        """测试获取拓扑图 JSON 数据"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        topology = analyzer.get_topology_json()

        assert 'nodes' in topology
        assert 'edges' in topology
        assert 'metadata' in topology
        assert len(topology['nodes']) > 0

    def test_get_topology_json_structure(self, sample_csv_file):
        """测试拓扑图 JSON 结构"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        topology = analyzer.get_topology_json()

        node = topology['nodes'][0]
        assert 'id' in node
        assert 'label' in node
        assert 'niche' in node
        assert 'color' in node
        assert 'flow' in node

    def test_get_topology_json_without_analysis_raises(self):
        """测试未分析时获取拓扑图 JSON 抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先执行分析"):
            analyzer.get_topology_json()


class TestGetDepartmentDetails:
    """测试获取科室详情"""

    def test_get_department_details(self, sample_csv_file):
        """测试获取科室详情"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        # 获取第一个科室的详情
        departments = analyzer.centrality_df['department'].tolist()
        details = analyzer.get_department_details(departments[0])

        assert details is not None
        assert 'department' in details
        assert 'in_degree' in details
        assert 'out_degree' in details
        assert 'ecological_niche' in details

    def test_get_nonexistent_department_returns_none(self, sample_csv_file):
        """测试获取不存在的科室返回 None"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        details = analyzer.get_department_details('不存在的科室')
        assert details is None


class TestGetNetworkSummary:
    """测试获取网络摘要"""

    def test_get_network_summary(self, sample_csv_file):
        """测试获取网络摘要"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        summary = analyzer.get_network_summary()

        assert 'num_nodes' in summary
        assert 'num_edges' in summary
        assert 'density' in summary
        assert 'avg_clustering' in summary
        assert 'num_communities' in summary
        assert summary['num_nodes'] > 0

    def test_get_network_summary_without_analysis_raises(self):
        """测试未分析时获取网络摘要抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先执行分析"):
            analyzer.get_network_summary()


class TestSDKIntegration:
    """SDK 集成测试"""

    def test_full_workflow(self, sample_csv_file, tmp_path):
        """测试完整工作流"""
        # 1. 加载并分析数据
        analyzer = EcosystemAnalyzer()
        results = analyzer.load_and_analyze(sample_csv_file)

        # 2. 获取各种信息
        summary = analyzer.get_network_summary()
        topology = analyzer.get_topology_json()
        report = analyzer.generate_report()

        # 3. 保存结果
        json_file = tmp_path / "full_workflow.json"
        analyzer.save_json(str(json_file))

        # 4. 验证结果
        assert summary['num_nodes'] > 0
        assert len(topology['nodes']) > 0
        assert 'executive_summary' in report
        assert json_file.exists()

    def test_chain_call_method(self, sample_csv_file):
        """测试链式调用方法"""
        summary = (
            EcosystemAnalyzer()
            .load_data(sample_csv_file)
            .build_network()
            .calculate_metrics()
            .get_network_summary()
        )

        assert summary['num_nodes'] > 0
        assert summary['num_edges'] > 0


class TestSaveVisualizations:
    """测试保存可视化"""

    def test_save_visualizations(self, sample_csv_file, tmp_path):
        """测试保存可视化图表"""
        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(sample_csv_file)

        output_dir = tmp_path / "charts"
        files = analyzer.save_visualizations(str(output_dir), formats=['png'])

        assert isinstance(files, dict)
        # 至少应该有 topology 相关文件

    def test_save_visualizations_without_analysis_raises(self, tmp_path):
        """测试未分析时保存可视化抛出异常"""
        analyzer = EcosystemAnalyzer()
        with pytest.raises(ValueError, match="请先执行分析"):
            analyzer.save_visualizations(str(tmp_path))
