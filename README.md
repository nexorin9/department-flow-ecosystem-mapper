# 科室流转生态拓扑图

将科室间转科患者流建模为生态系统，用网络科学和生态学指标量化科室间的「捕食-被捕食」关系，生成可视化的生态拓扑图和 LLM 叙述性分析，帮助医务科和院领导从系统层面理解患者流转规律和资源配置风险。

## 项目简介

在医院实际运营中，患者在不同科室之间的流转形成了一个复杂的生态系统。传统分析方法往往聚焦于单一科室或简单统计，难以揭示科室之间的深层依赖关系和资源竞争格局。

本项目将**生态学思维**引入医院科室流转分析：

- 将**科室**视为生态系统中的「物种」
- 将**患者流转**视为物种之间的「能量流动」（捕食关系）
- 入度高的科室（接收大量转科患者）=「顶级捕食者」
- 出度高的科室（转出大量患者）=「被捕食者」
- 桥梁科室 = 生态系统的关键节点

通过这套框架，管理者可以：
- 识别异常流转模式（如某科室过度依赖转出）
- 发现潜在的资源配置风险（如某「濒危物种」科室）
- 优化患者流转路径，提升整体运营效率

## 功能特性

### 核心功能

- **生态拓扑图可视化**：基于 NetworkX + Matplotlib 生成科室流转网络图，节点大小反映患者流量，颜色编码生态位类型
- **生态位分类**：自动将科室分类为「顶级捕食者」「濒危物种」「桥梁科室」「普通科室」
- **社区发现**：使用 Louvain 算法识别科室生态群落，发现紧密协作的科室集群
- **时序分析**：支持按日/周/月切片，分析流转规律的时间演变
- **LLM 报告生成**：调用 GPT API 生成结构化的叙述性分析报告，支持执行摘要和优化建议

### 技术亮点

- **多数据源支持**：CSV / JSON / Excel 格式的 HIS 转科记录
- **多模式部署**：Python CLI 本地分析、FastAPI 后端服务、TypeScript CLI 远程调用
- **降级策略**：LLM 不可用时自动切换为模板报告，保证功能可用性
- **多院区支持**：可按院区分别建模和分析

## 技术架构

```
                    ┌─────────────────┐
                    │   TypeScript    │
                    │   CLI (bin/)    │
                    └────────┬────────┘
                             │ HTTP
                    ┌────────▼────────┐
                    │  Python FastAPI  │
                    │  Backend (:8000) │
                    └────────┬────────┘
                             │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
   ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐
   │ Data Loader │  │  Network    │  │   Ecology    │
   │             │  │  Builder     │  │   Metrics    │
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          │                 │                 │
          └─────────────────┼─────────────────┘
                            │
                   ┌────────▼────────┐
                   │   Visualizer    │
                   │ (Topology/Niche)│
                   └────────┬────────┘
                            │
                   ┌────────▼────────┐
                   │   LLM Reporter  │
                   │  (GPT Analysis) │
                   └─────────────────┘
```

## 技术栈

- **Python 3.9+**：核心分析引擎（NetworkX、SciPy、Pandas）
- **FastAPI**：HTTP API 服务
- **TypeScript + Node.js**：CLI 入口
- **Matplotlib / D3.js**：可视化
- **OpenAI GPT API**：叙述性报告生成

## 使用说明

### 环境准备

```bash
# Python 环境（Linux/Mac）
./scripts/setup_python.sh

# Windows
.\scripts\setup_python.ps1

# 安装 Node.js 依赖
npm install
```

### 快速开始

#### 1. 分析转科数据

```bash
# Python CLI
python -m ecosystem_mapper.cli analyze --input data/sample_transfer_data.csv

# TypeScript CLI
npm run cli -- upload --file data/sample_transfer_data.csv
npm run cli -- analyze
```

#### 2. 生成可视化

```bash
python -m ecosystem_mapper.cli visualize \
  --input data/sample_transfer_data.csv \
  --output output/
```

#### 3. 获取 LLM 分析报告

```bash
# 配置 API Key
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY

# 生成报告
python -m ecosystem_mapper.cli report --input data/sample_transfer_data.csv
```

#### 4. 启动 API 服务

```bash
python -m ecosystem_mapper.api_server --port 8000
```

### 输出说明

| 输出文件 | 说明 |
|---------|------|
| `topology_*.png` | 科室流转拓扑图 |
| `niche_scatter_*.png` | 生态位分布散点图 |
| `community_*.png` | 科室社区结构图 |
| `temporal_heatmap_*.png` | 时序变化热力图 |
| `ecology_report_*.json` | LLM 生成的叙述性分析报告 |

## 项目结构

```
department-flow-ecosystem-mapper/
├── bin/                    # TypeScript CLI 入口
│   └── cli.ts
├── lib/                    # TypeScript 核心逻辑
│   ├── types.ts
│   └── api.ts
├── src/
│   └── ecosystem_mapper/   # Python 包
│       ├── __init__.py
│       ├── data_loader.py
│       ├── network_builder.py
│       ├── ecology_metrics.py
│       ├── visualizer.py
│       ├── llm_reporter.py
│       └── cli.py
├── templates/              # HTML 模板
├── data/                   # 示例数据
├── output/                 # 分析输出
├── scripts/                # 环境配置脚本
├── requirements.txt
├── package.json
└── README.md
```

## 适用场景

- **医务科**：监控科室流转规律，发现异常流转模式
- **院领导**：获取执行摘要，了解资源配置风险
- **信息科**：生成工单说明，支撑接口优化决策
- **质控办**：分析科室间协作效率，支持绩效考评

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
