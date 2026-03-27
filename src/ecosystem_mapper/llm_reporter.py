"""
LLM报告生成模块 - llm_reporter.py
调用 LLM API 生成叙述性生态分析报告
"""

import json
import os
from typing import Dict, Optional

from dotenv import load_dotenv

# 尝试加载 .env 文件
load_dotenv()


def _format_float(value, fmt=".4f"):
    """格式化浮点数，处理 N/A 情况"""
    if value == "N/A" or value is None:
        return "N/A"
    try:
        return format(float(value), fmt)
    except (ValueError, TypeError):
        return "N/A"


def build_analysis_prompt(ecology_metrics: Dict, topology_data: Dict, department_classification: Dict) -> str:
    """
    构建发送给 LLM 的分析提示词
    """
    prompt = f"""
## 科室流转生态分析报告

### 生态概况
- 网络节点数（科室数）: {ecology_metrics.get("num_nodes", "N/A")}
- 网络边数（流转关系数）: {ecology_metrics.get("num_edges", "N/A")}
- 网络密度: {_format_float(ecology_metrics.get("density", "N/A"))}
- 平均路径长度: {ecology_metrics.get("avg_path_length", "N/A")}
- 聚类系数: {_format_float(ecology_metrics.get("avg_clustering", "N/A"))}

### 科室分类
请分析以下科室的生态位分类：
{json.dumps(department_classification, ensure_ascii=False, indent=2)}

### 拓扑数据
节点和边信息：
{json.dumps(topology_data, ensure_ascii=False, indent=2)[:2000]}

### 分析要求
1. 识别「顶级捕食者」科室（患者流出远大于流入）和「濒危物种」科室（患者流入远大于流出）
2. 找出扮演「桥梁」角色的科室（连接不同群落）
3. 分析整体流转网络的健康程度
4. 提出资源配置优化建议（如何平衡患者流）

请生成一份结构化的中文分析报告，包含：
- 执行摘要（100字以内）
- 生态概况分析
- 异常科室预警
- 优化建议
"""
    return prompt


def call_llm_api(prompt: str, api_key: Optional[str] = None) -> str:
    """
    调用 OpenAI GPT API 生成报告
    """
    api_key = api_key or os.getenv("OPENAI_API_KEY")

    if not api_key or api_key == "your_api_key_here":
        return generate_fallback_report()

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "你是一位医院管理专家，擅长分析科室间的患者流转数据，提供专业的管理建议。",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=1500,
        )

        return response.choices[0].message.content
    except Exception as e:
        print(f"LLM API 调用失败: {e}，使用降级策略")
        return generate_fallback_report()


def parse_llm_response(response: str) -> Dict:
    """
    解析 LLM 返回的报告（这里简化处理，直接返回文本）
    """
    return {"report": response, "format": "text"}


def generate_executive_summary(ecology_metrics: Dict, department_classification: Dict) -> str:
    """
    生成院领导级别的执行摘要（1页）
    """
    total_flow = sum(department_classification.get(d, {}).get("in_degree", 0) for d in department_classification)

    top_predators = [
        d for d, info in department_classification.items() if info.get("ecological_niche") == "顶级捕食者"
    ][:3]

    endangered = [d for d, info in department_classification.items() if info.get("ecological_niche") == "濒危物种"][:3]

    summary = f"""
## 执行摘要

本院科室流转生态分析已完成。

**整体情况**：
- 共涉及 {ecology_metrics.get("num_nodes", "N/A")} 个科室
- 总转科患者 {total_flow} 人次
- 网络密度 {_format_float(ecology_metrics.get("density", 0), ".2%")}

**重点关注**：
- 需关注科室（患者流出为主）：{", ".join(top_predators) if top_predators else "无"}
- 需支持科室（患者流入为主）：{", ".join(endangered) if endangered else "无"}

**建议**：请查看完整报告获取详细分析。
"""
    return summary


def generate_department_alerts(department_classification: Dict) -> list:
    """
    生成异常科室预警
    """
    alerts = []

    for dept, info in department_classification.items():
        niche = info.get("ecological_niche", "普通科室")
        if niche == "顶级捕食者":
            alerts.append(
                {
                    "department": dept,
                    "alert_type": "warning",
                    "message": f"科室 {dept} 患者流出量远大于流入量，可能存在资源过度输出风险",
                }
            )
        elif niche == "濒危物种":
            alerts.append(
                {
                    "department": dept,
                    "alert_type": "info",
                    "message": f"科室 {dept} 患者流入量远大于流出量，可能需要增加资源投入",
                }
            )

    return alerts


def generate_optimization_suggestions(ecology_metrics: Dict, department_classification: Dict) -> list:
    """
    生成资源配置优化建议
    """
    suggestions = []

    # 基于网络密度建议
    density = ecology_metrics.get("density", 0)
    if density < 0.1:
        suggestions.append("网络密度较低，建议加强科室间的转科协作机制")
    elif density > 0.3:
        suggestions.append("网络密度较高，建议关注关键流转节点的负载均衡")

    # 基于濒危物种建议
    endangered = [d for d, info in department_classification.items() if info.get("ecological_niche") == "濒危物种"]
    if endangered:
        suggestions.append(f"建议关注以下濒危科室的资源配置：{', '.join(endangered)}")

    # 基于顶级捕食者建议
    predators = [d for d, info in department_classification.items() if info.get("ecological_niche") == "顶级捕食者"]
    if predators:
        suggestions.append(f"建议评估以下科室的患者转出合理性：{', '.join(predators)}")

    return suggestions


def generate_fallback_report() -> str:
    """
    降级策略：LLM 不可用时生成模板报告
    """
    return """
## 科室流转生态分析报告（模板）

### 执行摘要
LLM API 暂不可用，以下为基于规则生成的模板报告。

### 生态概况
请配置 OPENAI_API_KEY 以获取完整分析。

### 异常科室预警
暂无数据。

### 优化建议
暂无数据。

---
*提示：配置 .env 文件中的 OPENAI_API_KEY 可获取 AI 生成的详细分析报告*
"""
