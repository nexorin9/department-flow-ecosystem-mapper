# Department Flow Ecosystem Mapper

Modeling inter-department patient transfer flows as an ecosystem, using network science and ecological metrics to quantify "predator-prey" relationships between departments, generating visualized ecological topology maps and LLM narrative analysis to help medical affairs departments and hospital leadership understand patient transfer patterns and resource allocation risks at the system level.

## Project Overview

In actual hospital operations, patient transfers between departments form a complex ecosystem. Traditional analysis methods often focus on individual departments or simple statistics, making it difficult to reveal deep interdependencies and resource competition patterns among departments.

This project introduces **ecological thinking** into hospital department transfer analysis:

- **Departments** are treated as "species" in the ecosystem
- **Patient transfers** are treated as "energy flow" between species (predator-prey relationships)
- Departments with high in-degree (receiving many transferred patients) = "Top predators"
- Departments with high out-degree (transferring out many patients) = "Prey"
- Bridge departments = Key nodes in the ecosystem

Through this framework, managers can:
- Identify abnormal transfer patterns (e.g., over-reliance on transfers out of a department)
- Discover potential resource allocation risks (e.g., "endangered species" departments)
- Optimize patient transfer paths and improve overall operational efficiency

## Features

### Core Features

- **Ecological Topology Visualization**: Generate department transfer network graphs based on NetworkX + Matplotlib, with node sizes reflecting patient flow and colors encoding ecological niche types
- **Ecological Niche Classification**: Automatically classify departments as "Top Predator," "Endangered Species," "Bridge Department," or "Ordinary Department"
- **Community Detection**: Use Louvain algorithm to identify department ecological communities and discover closely collaborating department clusters
- **Temporal Analysis**: Support daily/weekly/monthly slicing to analyze temporal evolution of transfer patterns
- **LLM Report Generation**: Call GPT API to generate structured narrative analysis reports, including executive summaries and optimization suggestions

### Technical Highlights

- **Multi-source Data Support**: CSV / JSON / Excel format HIS transfer records
- **Multi-mode Deployment**: Python CLI local analysis, FastAPI backend service, TypeScript CLI remote invocation
- **Fallback Strategy**: Automatically switch to template reports when LLM is unavailable, ensuring functionality
- **Multi-campus Support**: Can model and analyze separately by campus

## Technical Architecture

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

## Tech Stack

- **Python 3.9+**: Core analysis engine (NetworkX, SciPy, Pandas)
- **FastAPI**: HTTP API service
- **TypeScript + Node.js**: CLI entry point
- **Matplotlib / D3.js**: Visualization
- **OpenAI GPT API**: Narrative report generation

## Usage

### Environment Setup

```bash
# Python environment (Linux/Mac)
./scripts/setup_python.sh

# Windows
.\scripts\setup_python.ps1

# Install Node.js dependencies
npm install
```

### Quick Start

#### 1. Analyze Transfer Data

```bash
# Python CLI
python -m ecosystem_mapper.cli analyze --input data/sample_transfer_data.csv

# TypeScript CLI
npm run cli -- upload --file data/sample_transfer_data.csv
npm run cli -- analyze
```

#### 2. Generate Visualization

```bash
python -m ecosystem_mapper.cli visualize \
  --input data/sample_transfer_data.csv \
  --output output/
```

#### 3. Get LLM Analysis Report

```bash
# Configure API Key
cp .env.example .env
# Edit .env and fill in OPENAI_API_KEY

# Generate report
python -m ecosystem_mapper.cli report --input data/sample_transfer_data.csv
```

#### 4. Start API Service

```bash
python -m ecosystem_mapper.api_server --port 8000
```

### Output Description

| Output File | Description |
|-------------|-------------|
| `topology_*.png` | Department transfer topology map |
| `niche_scatter_*.png` | Ecological niche distribution scatter plot |
| `community_*.png` | Department community structure diagram |
| `temporal_heatmap_*.png` | Temporal change heatmap |
| `ecology_report_*.json` | LLM-generated narrative analysis report |

## Project Structure

```
department-flow-ecosystem-mapper/
├── bin/                    # TypeScript CLI entry point
│   └── cli.ts
├── lib/                    # TypeScript core logic
│   ├── types.ts
│   └── api.ts
├── src/
│   └── ecosystem_mapper/   # Python package
│       ├── __init__.py
│       ├── data_loader.py
│       ├── network_builder.py
│       ├── ecology_metrics.py
│       ├── visualizer.py
│       ├── llm_reporter.py
│       └── cli.py
├── templates/              # HTML templates
├── data/                   # Sample data
├── output/                 # Analysis output
├── scripts/                # Environment setup scripts
├── requirements.txt
├── package.json
└── README.md
```

## Use Cases

- **Medical Affairs Department**: Monitor department transfer patterns and discover abnormal transfer modes
- **Hospital Leadership**: Get executive summaries and understand resource allocation risks
- **Information Technology Department**: Generate work order descriptions and support interface optimization decisions
- **Quality Control Office**: Analyze inter-department collaboration efficiency and support performance evaluation

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
