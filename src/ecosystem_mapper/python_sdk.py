"""
Python API SDK - python_sdk.py
提供 Python API 封装，方便其他 Python 项目直接调用生态分析功能
"""

import json
from typing import Any, Dict, List, Optional

import networkx as nx
import pandas as pd

from ecosystem_mapper.data_loader import filter_by_hospital, load_transfer_data, validate_data
from ecosystem_mapper.ecology_metrics import (
    calculate_centrality,
    calculate_network_metrics,
    classify_ecological_niche,
    compare_temporal_changes,
    detect_communities,
)
from ecosystem_mapper.llm_reporter import (
    build_analysis_prompt,
    call_llm_api,
    generate_department_alerts,
    generate_executive_summary,
    generate_optimization_suggestions,
    parse_llm_response,
)
from ecosystem_mapper.network_builder import build_transfer_network
from ecosystem_mapper.visualizer import generate_topology_json, save_figures


class EcosystemAnalyzer:
    """
    科室流转生态分析器

    封装 data_loader + network_builder + ecology_metrics 提供一站式分析功能

    示例用法:
        analyzer = EcosystemAnalyzer()
        result = analyzer.load_and_analyze("data/sample.csv")
        print(result['ecology_metrics'])
    """

    def __init__(self):
        """初始化分析器"""
        self.df: Optional[pd.DataFrame] = None
        self.G: Optional[nx.DiGraph] = None
        self.centrality_df: Optional[pd.DataFrame] = None
        self.ecology_metrics: Optional[Dict[str, Any]] = None
        self.communities: Optional[Dict[str, List[str]]] = None
        self.hospital_id: Optional[str] = None

    def load_data(
        self, file_path: str, column_mapping: Optional[Dict[str, str]] = None, hospital_id: Optional[str] = None
    ) -> "EcosystemAnalyzer":
        """
        加载转科数据

        Args:
            file_path: 数据文件路径（CSV/JSON/Excel）
            column_mapping: 字段映射配置，如 {'patient_id': '患者ID'}
            hospital_id: 可选，按院区ID过滤

        Returns:
            self（支持链式调用）
        """
        self.df = load_transfer_data(file_path, column_mapping)
        validate_data(self.df)

        if hospital_id:
            self.df = filter_by_hospital(self.df, hospital_id)
            self.hospital_id = hospital_id

        return self

    def build_network(self) -> "EcosystemAnalyzer":
        """
        构建流转网络

        Returns:
            self（支持链式调用）
        """
        if self.df is None:
            raise ValueError("请先调用 load_data() 加载数据")

        self.G = build_transfer_network(self.df)
        return self

    def calculate_metrics(self) -> "EcosystemAnalyzer":
        """
        计算生态指标

        Returns:
            self（支持链式调用）
        """
        if self.G is None:
            raise ValueError("请先调用 build_network() 构建网络")

        # 计算中心性指标
        self.centrality_df = calculate_centrality(self.G)

        # 生态位分类
        self.centrality_df = classify_ecological_niche(self.G, self.centrality_df)

        # 计算网络级指标
        self.ecology_metrics = calculate_network_metrics(self.G)

        # 社区发现
        self.communities = detect_communities(self.G)

        return self

    def load_and_analyze(
        self, file_path: str, column_mapping: Optional[Dict[str, str]] = None, hospital_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        一站式加载并分析转科数据

        Args:
            file_path: 数据文件路径
            column_mapping: 字段映射配置
            hospital_id: 可选，按院区ID过滤

        Returns:
            Dict: 包含所有分析结果的字典
        """
        self.load_data(file_path, column_mapping, hospital_id)
        self.build_network()
        self.calculate_metrics()

        return self.get_results()

    def get_results(self) -> Dict[str, Any]:
        """
        获取分析结果

        Returns:
            Dict: 包含以下键的字典:
                - df: 原始 DataFrame
                - network: networkx.DiGraph 对象
                - centrality: 科室中心性指标 DataFrame
                - ecology_metrics: 网络级指标字典
                - communities: 社区划分字典
                - topology_json: 前端可视化 JSON 数据
                - department_info: 科室详情字典
        """
        if self.G is None or self.centrality_df is None:
            raise ValueError("请先执行分析")

        # 生成拓扑图 JSON
        topology_json = generate_topology_json(self.G, self.centrality_df, self.communities)

        # 科室详情字典
        department_info = {}
        for _, row in self.centrality_df.iterrows():
            dept = row["department"]
            department_info[dept] = {
                "in_degree": int(row["in_degree"]),
                "out_degree": int(row["out_degree"]),
                "betweenness_centrality": float(row["betweenness_centrality"]),
                "pagerank": float(row["pagerank"]),
                "ecological_niche": row["ecological_niche"],
            }

        # 处理网络指标中的 None 值
        ecology_metrics = dict(self.ecology_metrics)
        if ecology_metrics.get("avg_path_length") is None:
            ecology_metrics["avg_path_length"] = 0.0
        if ecology_metrics.get("avg_path_length") == float("inf"):
            ecology_metrics["avg_path_length"] = 0.0

        return {
            "df": self.df,
            "network": self.G,
            "centrality": self.centrality_df,
            "ecology_metrics": ecology_metrics,
            "communities": self.communities,
            "topology_json": topology_json,
            "department_info": department_info,
            "hospital_id": self.hospital_id,
        }

    def generate_report(self, api_key: Optional[str] = None) -> Dict[str, Any]:
        """
        生成分析报告

        Args:
            api_key: OpenAI API Key（可选，默认从环境变量读取）

        Returns:
            Dict: 包含报告内容的字典
        """
        if self.G is None:
            raise ValueError("请先执行分析")

        results = self.get_results()

        # 生成执行摘要
        executive_summary = generate_executive_summary(results["ecology_metrics"], results["department_info"])

        # 生成科室预警
        alerts = generate_department_alerts(results["department_info"])

        # 生成优化建议
        suggestions = generate_optimization_suggestions(results["ecology_metrics"], results["department_info"])

        # 如果有 API key，生成 LLM 报告
        llm_report = None
        if api_key or self._has_api_key():
            prompt = build_analysis_prompt(
                results["ecology_metrics"], results["topology_json"], results["department_info"]
            )
            llm_response = call_llm_api(prompt, api_key)
            llm_report = parse_llm_response(llm_response)

        return {
            "executive_summary": executive_summary,
            "alerts": alerts,
            "suggestions": suggestions,
            "llm_report": llm_report,
        }

    def save_visualizations(self, output_dir: str, formats: Optional[List[str]] = None) -> Dict[str, str]:
        """
        保存可视化图表

        Args:
            output_dir: 输出目录
            formats: 输出格式列表，默认 ['png']

        Returns:
            Dict: 输出文件路径
        """
        if self.G is None or self.centrality_df is None:
            raise ValueError("请先执行分析")

        return save_figures(self.centrality_df, self.G, output_dir, formats, self.df)

    def compare_periods(
        self, file_path: str, column_mapping: Optional[Dict[str, str]] = None, hospital_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        与另一个时段的数据进行对比分析

        Args:
            file_path: 另一个时段的数据文件路径
            column_mapping: 字段映射配置
            hospital_id: 可选，按院区ID过滤

        Returns:
            Dict: 对比分析结果
        """
        if self.G is None:
            raise ValueError("请先对本时段数据执行分析")

        # 加载新数据
        other_df = load_transfer_data(file_path, column_mapping)
        validate_data(other_df)

        if hospital_id:
            other_df = filter_by_hospital(other_df, hospital_id)

        # 构建新网络
        other_G = build_transfer_network(other_df)

        # 计算新数据的指标
        other_centrality = calculate_centrality(other_G)
        other_centrality = classify_ecological_niche(other_G, other_centrality)

        # 时段对比
        comparison = compare_temporal_changes(self.G, other_G, self.centrality_df, other_centrality)

        return comparison

    def to_json(self, include_raw_data: bool = False) -> str:
        """
        序列化分析结果为 JSON 字符串

        Args:
            include_raw_data: 是否包含原始 DataFrame 数据

        Returns:
            str: JSON 字符串
        """
        if self.G is None:
            raise ValueError("请先执行分析")

        results = self.get_results()

        # 转换 networkx 图为可序列化格式
        network_data = {
            "nodes": list(results["network"].nodes()),
            "edges": [
                {"source": u, "target": v, "weight": d.get("weight", 1)}
                for u, v, d in results["network"].edges(data=True)
            ],
        }

        output = {
            "ecology_metrics": results["ecology_metrics"],
            "communities": results["communities"],
            "topology_json": results["topology_json"],
            "department_info": results["department_info"],
            "hospital_id": results["hospital_id"],
            "network": network_data,
        }

        if include_raw_data and results["df"] is not None:
            # 转换 Timestamp 为字符串以支持 JSON 序列化
            df_copy = results["df"].copy()
            for col in df_copy.columns:
                if hasattr(df_copy[col], "dt"):
                    df_copy[col] = df_copy[col].astype(str)
            output["raw_data"] = df_copy.to_dict(orient="records")

        return json.dumps(output, ensure_ascii=False, indent=2)

    def save_json(self, output_path: str, include_raw_data: bool = False) -> None:
        """
        保存分析结果到 JSON 文件

        Args:
            output_path: 输出文件路径
            include_raw_data: 是否包含原始 DataFrame 数据
        """
        json_str = self.to_json(include_raw_data)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)

    @classmethod
    def from_json(cls, json_str: str) -> "EcosystemAnalyzer":
        """
        从 JSON 字符串恢复分析结果

        Args:
            json_str: JSON 字符串

        Returns:
            EcosystemAnalyzer: 恢复的分析器实例
        """
        data = json.loads(json_str)

        analyzer = cls()

        # 恢复网络
        G = nx.DiGraph()
        G.add_nodes_from(data["network"]["nodes"])
        for edge in data["network"]["edges"]:
            G.add_edge(edge["source"], edge["target"], weight=edge["weight"])
        analyzer.G = G

        # 恢复中心性 DataFrame
        analyzer.centrality_df = pd.DataFrame.from_dict(data["department_info"], orient="index")
        analyzer.centrality_df.index.name = "department"
        analyzer.centrality_df = analyzer.centrality_df.reset_index()

        # 恢复网络指标
        analyzer.ecology_metrics = data["ecology_metrics"]

        # 恢复社区
        analyzer.communities = data.get("communities", {})

        # 恢复院区
        analyzer.hospital_id = data.get("hospital_id")

        return analyzer

    @classmethod
    def load_json(cls, file_path: str) -> "EcosystemAnalyzer":
        """
        从 JSON 文件加载分析结果

        Args:
            file_path: JSON 文件路径

        Returns:
            EcosystemAnalyzer: 恢复的分析器实例
        """
        with open(file_path, "r", encoding="utf-8") as f:
            json_str = f.read()
        return cls.from_json(json_str)

    def _has_api_key(self) -> bool:
        """检查是否配置了 OpenAI API Key"""
        import os

        from dotenv import load_dotenv

        load_dotenv()
        api_key = os.getenv("OPENAI_API_KEY", "")
        return bool(api_key and api_key != "your_api_key_here")

    def get_topology_json(self) -> Dict[str, Any]:
        """
        获取拓扑图 JSON 数据（用于前端可视化）

        Returns:
            Dict: 拓扑图数据
        """
        if self.G is None or self.centrality_df is None:
            raise ValueError("请先执行分析")
        return generate_topology_json(self.G, self.centrality_df, self.communities)

    def get_department_details(self, department: str) -> Optional[Dict[str, Any]]:
        """
        获取指定科室的详细信息

        Args:
            department: 科室名称

        Returns:
            Dict: 科室详情，如果不存在返回 None
        """
        if self.centrality_df is None:
            raise ValueError("请先执行分析")

        row = self.centrality_df[self.centrality_df["department"] == department]
        if len(row) == 0:
            return None

        row = row.iloc[0]
        return {
            "department": department,
            "in_degree": int(row["in_degree"]),
            "out_degree": int(row["out_degree"]),
            "betweenness_centrality": float(row["betweenness_centrality"]),
            "pagerank": float(row["pagerank"]),
            "ecological_niche": row["ecological_niche"],
            "total_flow": int(row["in_degree"] + row["out_degree"]),
        }

    def get_network_summary(self) -> Dict[str, Any]:
        """
        获取网络摘要信息

        Returns:
            Dict: 网络摘要
        """
        if self.ecology_metrics is None:
            raise ValueError("请先执行分析")

        return {
            "num_nodes": self.ecology_metrics.get("num_nodes", 0),
            "num_edges": self.ecology_metrics.get("num_edges", 0),
            "density": self.ecology_metrics.get("density", 0.0),
            "avg_clustering": self.ecology_metrics.get("avg_clustering", 0.0),
            "avg_path_length": self.ecology_metrics.get("avg_path_length", 0.0),
            "num_communities": len(self.communities) if self.communities else 0,
        }
