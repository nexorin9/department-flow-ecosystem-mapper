"""
Pydantic 数据模型 - models.py
定义 API 请求和响应的数据模型
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class TransferRecord(BaseModel):
    """转科记录数据模型"""

    patient_id: str
    from_dept: str
    to_dept: str
    transfer_time: str
    diagnosis: Optional[str] = None
    hospital_id: Optional[str] = None


class TransferUploadRequest(BaseModel):
    """上传转科数据请求"""

    records: List[TransferRecord]
    hospital_id: Optional[str] = None


class TransferUploadResponse(BaseModel):
    """上传转科数据响应"""

    success: bool
    message: str
    records_count: int


class DepartmentMetrics(BaseModel):
    """科室生态指标"""

    department: str
    in_degree: float
    out_degree: float
    betweenness_centrality: float
    pagerank: float
    ecological_niche: str


class EcologyMetricsResponse(BaseModel):
    """生态指标响应"""

    num_nodes: int
    num_edges: int
    density: float
    avg_path_length: float
    avg_clustering: float
    departments: List[DepartmentMetrics]


class CommunityResponse(BaseModel):
    """社区发现响应"""

    communities: Dict[str, List[str]]


class EcologyAnalyzeRequest(BaseModel):
    """生态分析请求"""

    hospital_id: Optional[str] = None


class TopologyNode(BaseModel):
    """拓扑图节点"""

    id: str
    label: str
    size: Optional[float] = 1.0
    color: Optional[str] = "#666666"
    niche: Optional[str] = "普通科室"
    in_degree: Optional[float] = 0.0
    out_degree: Optional[float] = 0.0
    pagerank: Optional[float] = 0.0
    betweenness_centrality: Optional[float] = 0.0
    community: Optional[int] = None
    community_color: Optional[str] = None


class TopologyEdge(BaseModel):
    """拓扑图边"""

    source: str
    target: str
    weight: float


class TopologyDataResponse(BaseModel):
    """拓扑图数据响应"""

    nodes: List[TopologyNode]
    edges: List[TopologyEdge]
    metrics: EcologyMetricsResponse
    communities: Dict[str, List[str]]


class LLMReportResponse(BaseModel):
    """LLM 报告响应"""

    success: bool
    report: str
    executive_summary: str
    alerts: List[Dict[str, Any]]
    suggestions: List[str]
    is_fallback: bool = False


class HealthResponse(BaseModel):
    """健康检查响应"""

    status: str
    timestamp: str
    version: str = "1.0.0"
