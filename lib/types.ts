/**
 * 共享类型定义
 * 科室流转生态拓扑图
 */

// 转科记录
export interface TransferRecord {
  patient_id: string;        // 患者ID
  from_dept: string;        // 源科室
  to_dept: string;          // 目标科室
  transfer_time: string;    // 转科时间 (ISO 格式)
  diagnosis?: string;       // 诊断（可选）
  hospital_id?: string;     // 院区ID（可选）
}

// 科室节点
export interface DepartmentNode {
  id: string;               // 科室名称
  patient_inflow: number;   // 患者流入量
  patient_outflow: number;  // 患者流出量
  net_flow: number;         // 净流量 (流入-流出)
  ecological_niche: EcologicalNiche;  // 生态位类型
}

// 生态位类型
export enum EcologicalNiche {
  TOP_PREDATOR = 'TOP_PREDATOR',     // 顶级捕食者 (出度 >> 入度)
  ENDANGERED = 'ENDANGERED',         // 濒危物种 (入度 >> 出度)
  BRIDGE = 'BRIDGE',                 // 桥梁科室 (中介中心性高)
  ORDINARY = 'ORDINARY'              // 普通科室
}

// 生态指标
export interface EcosystemMetrics {
  department_nodes: DepartmentNode[];           // 科室节点列表
  centrality: CentralityMetrics;                // 中心性指标
  community_structure: CommunityStructure;      // 社区结构
  network_metrics: NetworkMetrics;              // 网络指标
}

// 中心性指标
export interface CentralityMetrics {
  in_degree: Record<string, number>;             // 入度
  out_degree: Record<string, number>;           // 出度
  betweenness_centrality: Record<string, number>; // 中介中心性
  pagerank: Record<string, number>;             // PageRank
}

// 社区结构
export interface CommunityStructure {
  communities: string[][];                      // 社区列表
  modularity: number;                           // 模块度
}

// 网络指标
export interface NetworkMetrics {
  node_count: number;          // 节点数
  edge_count: number;           // 边数
  density: number;              // 网络密度
  avg_path_length: number;      // 平均路径长度
  clustering_coefficient: number; // 聚类系数
}

// 科室生态指标
export interface DepartmentMetrics {
  department: string;
  in_degree: number;
  out_degree: number;
  betweenness_centrality: number;
  pagerank: number;
  ecological_niche: string;
}

// 拓扑图数据 (与 /api/ecology/topology 返回的 TopologyDataResponse 对应)
export interface TopologyData {
  nodes: TopologyNode[];        // 拓扑节点
  edges: TopologyEdge[];         // 拓扑边
  metrics: {
    num_nodes: number;
    num_edges: number;
    density: number;
    avg_path_length: number;
    avg_clustering: number;
    departments: DepartmentMetrics[];
  };
  communities: Record<string, string[]>;
}

// 拓扑节点
export interface TopologyNode {
  id: string;                   // 科室名称
  size: number;                 // 节点大小 (基于患者流量)
  color: string;                // 颜色 (基于生态位)
  x?: number;                   // 布局 X 坐标
  y?: number;                   // 布局 Y 坐标
  metrics: {
    in_degree: number;
    out_degree: number;
    pagerank: number;
    ecological_niche: string;
  };
}

// 拓扑边
export interface TopologyEdge {
  source: string;               // 源科室
  target: string;               // 目标科室
  weight: number;               // 权重 (转科患者数)
}

// LLM 报告 (与 /api/ecology/report 返回的 LLMReportResponse 对应)
export interface LLMReport {
  success: boolean;
  report: string;
  executive_summary: string;
  alerts: any[];
  suggestions: string[];
  is_fallback: boolean;
}

// 预警信息
export interface Alert {
  department: string;           // 科室名称
  alert_type: AlertType;        // 预警类型
  description: string;          // 描述
  severity: 'HIGH' | 'MEDIUM' | 'LOW';  // 严重程度
}

// 预警类型
export enum AlertType {
  TOP_PREDATOR_OVERLOAD = 'TOP_PREDATOR_OVERLOAD',   // 顶级捕食者过载
  ENDANGERED_SPECIES = 'ENDANGERED_SPECIES',         // 濒危物种
  BRIDGE_BREAK = 'BRIDGE_BREAK',                     // 桥梁断裂
  FLOW_ANOMALY = 'FLOW_ANOMALY'                      // 流量异常
}

// API 上传响应
export interface UploadResponse {
  success: boolean;
  message: string;
  records_count: number;
}

// API 分析响应 (与 /api/ecology/analyze 返回的 EcologyMetricsResponse 对应)
export interface AnalysisResponse {
  num_nodes: number;
  num_edges: number;
  density: number;
  avg_path_length: number;
  avg_clustering: number;
  departments: DepartmentMetrics[];
}

// API 错误响应
export interface ApiError {
  error: string;
  detail?: string;
}
