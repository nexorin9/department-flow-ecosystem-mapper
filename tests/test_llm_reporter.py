"""
LLM报告生成模块单元测试 - test_llm_reporter.py
"""

import pytest
import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from ecosystem_mapper.llm_reporter import (
    build_analysis_prompt,
    call_llm_api,
    parse_llm_response,
    generate_executive_summary,
    generate_department_alerts,
    generate_optimization_suggestions,
    generate_fallback_report
)


class TestBuildAnalysisPrompt:
    """测试构建分析提示词"""

    def test_build_prompt_with_valid_data(self):
        """测试使用有效数据构建提示词"""
        ecology_metrics = {
            'num_nodes': 5,
            'num_edges': 7,
            'density': 0.35,
            'avg_path_length': 2.3,
            'avg_clustering': 0.15
        }
        topology_data = {
            'nodes': [{'id': '内科', 'size': 10}],
            'edges': [{'source': '内科', 'target': '外科', 'weight': 5}]
        }
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者', 'in_degree': 2, 'out_degree': 8}
        }

        prompt = build_analysis_prompt(ecology_metrics, topology_data, department_classification)

        assert '科室流转生态分析报告' in prompt
        assert '5' in prompt  # num_nodes
        assert '7' in prompt  # num_edges
        assert '0.3500' in prompt  # density
        assert '内科' in prompt

    def test_build_prompt_with_empty_data(self):
        """测试使用空数据构建提示词"""
        prompt = build_analysis_prompt({}, {}, {})
        assert '科室流转生态分析报告' in prompt
        assert 'N/A' in prompt


class TestCallLlmApi:
    """测试 LLM API 调用"""

    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test_key'})
    def test_call_llm_api_no_key(self):
        """测试无 API key 时返回降级报告"""
        with patch.dict(os.environ, {'OPENAI_API_KEY': ''}):
            result = call_llm_api("test prompt")
            assert "模板" in result or "暂不可用" in result

    @patch('ecosystem_mapper.llm_reporter.os.getenv', return_value='your_api_key_here')
    def test_call_llm_api_placeholder_key(self, mock_getenv):
        """测试使用占位符 API key 时返回降级报告"""
        result = call_llm_api("test prompt")
        assert "模板" in result or "暂不可用" in result


class TestParseLlmResponse:
    """测试 LLM 响应解析"""

    def test_parse_text_response(self):
        """测试解析文本响应"""
        response = "这是一份分析报告"
        result = parse_llm_response(response)
        assert result['report'] == response
        assert result['format'] == 'text'


class TestGenerateExecutiveSummary:
    """测试生成执行摘要"""

    def test_generate_summary_with_data(self):
        """测试使用有效数据生成摘要"""
        ecology_metrics = {
            'num_nodes': 5,
            'density': 0.3
        }
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者', 'in_degree': 2, 'out_degree': 8},
            '外科': {'ecological_niche': '濒危物种', 'in_degree': 10, 'out_degree': 1},
            '儿科': {'ecological_niche': '普通科室', 'in_degree': 5, 'out_degree': 5}
        }

        summary = generate_executive_summary(ecology_metrics, department_classification)

        assert '执行摘要' in summary
        assert '5' in summary  # num_nodes
        assert '内科' in summary
        assert '外科' in summary

    def test_generate_summary_empty_classification(self):
        """测试空分类时的摘要生成"""
        summary = generate_executive_summary({}, {})
        assert '执行摘要' in summary
        assert '无' in summary  # 重点关注部分


class TestGenerateDepartmentAlerts:
    """测试生成科室预警"""

    def test_generate_alerts_predator(self):
        """测试顶级捕食者预警"""
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者', 'in_degree': 2, 'out_degree': 10}
        }

        alerts = generate_department_alerts(department_classification)

        assert len(alerts) == 1
        assert alerts[0]['department'] == '内科'
        assert alerts[0]['alert_type'] == 'warning'
        assert '资源过度输出' in alerts[0]['message']

    def test_generate_alerts_endangered(self):
        """测试濒危物种预警"""
        department_classification = {
            '外科': {'ecological_niche': '濒危物种', 'in_degree': 15, 'out_degree': 2}
        }

        alerts = generate_department_alerts(department_classification)

        assert len(alerts) == 1
        assert alerts[0]['department'] == '外科'
        assert alerts[0]['alert_type'] == 'info'
        assert '资源投入' in alerts[0]['message']

    def test_generate_alerts_normal(self):
        """测试普通科室无预警"""
        department_classification = {
            '儿科': {'ecological_niche': '普通科室', 'in_degree': 5, 'out_degree': 5}
        }

        alerts = generate_department_alerts(department_classification)
        assert len(alerts) == 0

    def test_generate_alerts_empty(self):
        """测试空数据无预警"""
        alerts = generate_department_alerts({})
        assert len(alerts) == 0


class TestGenerateOptimizationSuggestions:
    """测试生成优化建议"""

    def test_suggestions_low_density(self):
        """测试低密度网络建议"""
        ecology_metrics = {'density': 0.05}
        suggestions = generate_optimization_suggestions(ecology_metrics, {})

        assert any('协作机制' in s for s in suggestions)

    def test_suggestions_high_density(self):
        """测试高密度网络建议"""
        ecology_metrics = {'density': 0.4}
        suggestions = generate_optimization_suggestions(ecology_metrics, {})

        assert any('负载均衡' in s for s in suggestions)

    def test_suggestions_with_predators(self):
        """测试有顶级捕食者时的建议"""
        ecology_metrics = {'density': 0.2}
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者'}
        }

        suggestions = generate_optimization_suggestions(ecology_metrics, department_classification)

        assert any('转出合理性' in s for s in suggestions)

    def test_suggestions_with_endangered(self):
        """测试有濒危物种时的建议"""
        ecology_metrics = {'density': 0.2}
        department_classification = {
            '外科': {'ecological_niche': '濒危物种'}
        }

        suggestions = generate_optimization_suggestions(ecology_metrics, department_classification)

        assert any('资源配置' in s for s in suggestions)

    def test_suggestions_empty(self):
        """测试空数据时的建议"""
        suggestions = generate_optimization_suggestions({}, {})
        assert isinstance(suggestions, list)


class TestGenerateFallbackReport:
    """测试降级报告生成"""

    def test_fallback_report_content(self):
        """测试降级报告内容"""
        report = generate_fallback_report()

        assert '科室流转生态分析报告' in report
        assert '模板' in report
        assert '暂不可用' in report
        assert 'OPENAI_API_KEY' in report

    def test_fallback_report_format(self):
        """测试降级报告格式"""
        report = generate_fallback_report()

        assert '执行摘要' in report
        assert '生态概况' in report
        assert '异常科室预警' in report
        assert '优化建议' in report


class TestLlmReporterIntegration:
    """LLM报告生成器集成测试"""

    def test_full_report_generation_flow(self):
        """测试完整报告生成流程"""
        ecology_metrics = {
            'num_nodes': 5,
            'num_edges': 7,
            'density': 0.35,
            'avg_path_length': 2.3,
            'avg_clustering': 0.15
        }
        topology_data = {
            'nodes': [
                {'id': '内科', 'size': 10},
                {'id': '外科', 'size': 8}
            ],
            'edges': [
                {'source': '内科', 'target': '外科', 'weight': 5}
            ]
        }
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者', 'in_degree': 2, 'out_degree': 8},
            '外科': {'ecological_niche': '濒危物种', 'in_degree': 10, 'out_degree': 1}
        }

        # 构建提示词
        prompt = build_analysis_prompt(ecology_metrics, topology_data, department_classification)
        assert '科室流转生态分析报告' in prompt

        # 生成执行摘要
        summary = generate_executive_summary(ecology_metrics, department_classification)
        assert '执行摘要' in summary

        # 生成预警
        alerts = generate_department_alerts(department_classification)
        assert len(alerts) == 2

        # 生成优化建议
        suggestions = generate_optimization_suggestions(ecology_metrics, department_classification)
        assert len(suggestions) > 0

        # 生成降级报告
        fallback = generate_fallback_report()
        assert '模板' in fallback

    def test_all_niches_classification(self):
        """测试所有生态位分类的预警生成"""
        department_classification = {
            '内科': {'ecological_niche': '顶级捕食者', 'in_degree': 2, 'out_degree': 10},
            '外科': {'ecological_niche': '濒危物种', 'in_degree': 10, 'out_degree': 1},
            '儿科': {'ecological_niche': '桥梁科室', 'in_degree': 5, 'out_degree': 5},
            '急诊科': {'ecological_niche': '普通科室', 'in_degree': 5, 'out_degree': 5}
        }

        alerts = generate_department_alerts(department_classification)

        # 顶级捕食者和濒危物种应该产生预警
        assert len(alerts) == 2
        alert_types = [a['alert_type'] for a in alerts]
        assert 'warning' in alert_types  # 顶级捕食者
        assert 'info' in alert_types  # 濒危物种
