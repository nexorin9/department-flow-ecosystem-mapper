#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SDK 使用示例 - sdk_usage_example.py

展示如何使用 EcosystemAnalyzer Python SDK 进行科室流转生态分析
"""

import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from ecosystem_mapper.python_sdk import EcosystemAnalyzer


def example_basic_usage():
    """基础用法：一站式加载和分析"""
    print("=" * 60)
    print("示例1：基础用法 - 一站式加载和分析")
    print("=" * 60)

    # 创建分析器
    analyzer = EcosystemAnalyzer()

    # 一站式加载并分析
    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'
    results = analyzer.load_and_analyze(str(data_path))

    # 打印网络摘要
    summary = analyzer.get_network_summary()
    print(f"\n网络摘要:")
    print(f"  科室数量: {summary['num_nodes']}")
    print(f"  流转关系: {summary['num_edges']}")
    print(f"  网络密度: {summary['density']:.4f}")
    print(f"  聚类系数: {summary['avg_clustering']:.4f}")
    print(f"  社区数量: {summary['num_communities']}")

    # 打印科室分类
    print(f"\n科室生态位分类:")
    for dept, info in results['department_info'].items():
        print(f"  {dept}: {info['ecological_niche']} "
              f"(入度={info['in_degree']}, 出度={info['out_degree']})")

    print("\n[成功] 基础用法示例完成")
    return results


def example_chain_call():
    """链式调用用法"""
    print("\n" + "=" * 60)
    print("示例2：链式调用用法")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    # 链式调用
    analyzer = (
        EcosystemAnalyzer()
        .load_data(str(data_path))
        .build_network()
        .calculate_metrics()
    )

    # 获取结果
    summary = analyzer.get_network_summary()
    print(f"\n链式调用结果:")
    print(f"  科室数量: {summary['num_nodes']}")
    print(f"  流转关系: {summary['num_edges']}")

    print("\n[成功] 链式调用示例完成")


def example_get_department_details():
    """获取科室详情"""
    print("\n" + "=" * 60)
    print("示例3：获取科室详情")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    analyzer = EcosystemAnalyzer()
    analyzer.load_and_analyze(str(data_path))

    # 获取所有科室详情
    print("\n所有科室详情:")
    for dept in analyzer.centrality_df['department'].tolist():
        details = analyzer.get_department_details(dept)
        if details:
            print(f"\n  {details['department']}:")
            print(f"    生态位: {details['ecological_niche']}")
            print(f"    入度(患者流入): {details['in_degree']}")
            print(f"    出度(患者流出): {details['out_degree']}")
            print(f"    总流量: {details['total_flow']}")
            print(f"    PageRank: {details['pagerank']:.4f}")
            print(f"    中介中心性: {details['betweenness_centrality']:.4f}")

    print("\n[成功] 科室详情示例完成")


def example_serialization():
    """序列化与反序列化"""
    print("\n" + "=" * 60)
    print("示例4：序列化与反序列化")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    # 第一次分析
    analyzer = EcosystemAnalyzer()
    analyzer.load_and_analyze(str(data_path))

    # 保存为 JSON
    output_path = Path(__file__).parent.parent / 'output' / 'sdk_results.json'
    output_path.parent.mkdir(exist_ok=True)
    analyzer.save_json(str(output_path), include_raw_data=False)
    print(f"\n已保存分析结果到: {output_path}")

    # 从 JSON 加载
    analyzer2 = EcosystemAnalyzer.load_json(str(output_path))
    summary2 = analyzer2.get_network_summary()
    print(f"\n从 JSON 恢复后的网络摘要:")
    print(f"  科室数量: {summary2['num_nodes']}")
    print(f"  流转关系: {summary2['num_edges']}")

    print("\n[成功] 序列化示例完成")


def example_report_generation():
    """生成分析报告"""
    print("\n" + "=" * 60)
    print("示例5：生成分析报告")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    analyzer = EcosystemAnalyzer()
    analyzer.load_and_analyze(str(data_path))

    # 生成报告（使用 fallback 模式，无真实 API Key）
    report = analyzer.generate_report()

    print("\n执行摘要:")
    print(report['executive_summary'])

    print("\n异常科室预警:")
    for alert in report['alerts']:
        print(f"  [{alert['alert_type'].upper()}] {alert['department']}: {alert['message']}")

    print("\n优化建议:")
    for i, suggestion in enumerate(report['suggestions'], 1):
        print(f"  {i}. {suggestion}")

    print("\n[成功] 报告生成示例完成")


def example_multi_hospital():
    """多院区分析"""
    print("\n" + "=" * 60)
    print("示例6：多院区分析")
    print("=" * 60)

    # 检查是否存在多院区数据
    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data_multi_hospital.csv'

    if not data_path.exists():
        print(f"\n多院区数据文件不存在: {data_path}")
        print("跳过多院区示例")
        return

    # 按院区分别分析
    for hospital_id in ['hospital_a', 'hospital_b']:
        print(f"\n--- 院区: {hospital_id} ---")

        analyzer = EcosystemAnalyzer()
        analyzer.load_and_analyze(str(data_path), hospital_id=hospital_id)

        summary = analyzer.get_network_summary()
        print(f"  科室数量: {summary['num_nodes']}")
        print(f"  流转关系: {summary['num_edges']}")

    print("\n[成功] 多院区分析示例完成")


def example_visualization():
    """保存可视化图表"""
    print("\n" + "=" * 60)
    print("示例7：保存可视化图表")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    analyzer = EcosystemAnalyzer()
    analyzer.load_and_analyze(str(data_path))

    # 保存图表
    output_dir = Path(__file__).parent.parent / 'output' / 'sdk_charts'
    output_dir.mkdir(exist_ok=True)

    files = analyzer.save_visualizations(str(output_dir), formats=['png'])
    print(f"\n已保存可视化图表:")
    for name, path in files.items():
        print(f"  {name}: {path}")

    print("\n[成功] 可视化示例完成")


def example_topology_json():
    """获取拓扑图 JSON（用于前端）"""
    print("\n" + "=" * 60)
    print("示例8：获取拓扑图 JSON")
    print("=" * 60)

    data_path = Path(__file__).parent.parent / 'data' / 'sample_transfer_data.csv'

    analyzer = EcosystemAnalyzer()
    analyzer.load_and_analyze(str(data_path))

    # 获取拓扑 JSON
    topology = analyzer.get_topology_json()

    print(f"\n拓扑图数据:")
    print(f"  节点数量: {len(topology['nodes'])}")
    print(f"  边数量: {len(topology['edges'])}")
    print(f"  元数据: {topology['metadata']}")

    print(f"\n节点示例 (前3个):")
    for node in topology['nodes'][:3]:
        print(f"  {node['id']}: 生态位={node['niche']}, 流量={node['flow']}")

    print("\n[成功] 拓扑图 JSON 示例完成")


def main():
    """运行所有示例"""
    print("\n" + "#" * 60)
    print("# 科室流转生态分析 SDK 使用示例")
    print("#" * 60)

    try:
        example_basic_usage()
        example_chain_call()
        example_get_department_details()
        example_serialization()
        example_report_generation()
        example_multi_hospital()
        example_visualization()
        example_topology_json()

        print("\n" + "#" * 60)
        print("# 所有示例运行完成！")
        print("#" * 60)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
