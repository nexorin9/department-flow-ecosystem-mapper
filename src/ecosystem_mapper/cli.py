"""
CLI 入口 - cli.py
使用 click 库实现命令行接口
"""

import json
import sys
from pathlib import Path

import click
from tqdm import tqdm

# 添加 src 目录到 path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ecosystem_mapper.data_loader import filter_by_hospital, get_available_hospitals, load_transfer_data, validate_data
from ecosystem_mapper.ecology_metrics import (
    calculate_centrality,
    calculate_network_metrics,
    classify_ecological_niche,
    compare_temporal_changes,
)
from ecosystem_mapper.llm_reporter import (
    build_analysis_prompt,
    call_llm_api,
    generate_department_alerts,
    generate_executive_summary,
    generate_optimization_suggestions,
)
from ecosystem_mapper.network_builder import build_transfer_network, export_network_to_json
from ecosystem_mapper.visualizer import generate_topology_json, save_comparison_figures, save_figures


class CLIFormatter:
    """CLI 格式化输出器"""

    def __init__(self, quiet: bool = False, json_output: bool = False):
        self.quiet = quiet
        self.json_output = json_output
        self._json_results = {}

    def info(self, message: str):
        """信息输出"""
        if not self.quiet and not self.json_output:
            click.echo(click.style(f"ℹ️  {message}", fg="cyan"))

    def success(self, message: str):
        """成功输出"""
        if not self.quiet:
            click.echo(click.style(f"✅ {message}", fg="green"))

    def warning(self, message: str):
        """警告输出"""
        if not self.quiet:
            click.echo(click.style(f"⚠️  {message}", fg="yellow"))

    def error(self, message: str):
        """错误输出"""
        click.echo(click.style(f"❌ {message}", fg="red"), err=True)

    def verbose(self, message: str, verbose: bool):
        """详细输出"""
        if verbose and not self.quiet and not self.json_output:
            click.echo(click.style(f"   {message}", fg="gray"))

    def json(self, key: str, value):
        """存储 JSON 输出数据"""
        self._json_results[key] = value

    def output_json(self):
        """输出 JSON 结果"""
        if self.json_output:
            click.echo(json.dumps(self._json_results, ensure_ascii=False, indent=2))

    def get_results(self) -> dict:
        """获取 JSON 结果字典"""
        return self._json_results


@click.group()
@click.version_option(version="0.1.0")
@click.option("--quiet", "-q", is_flag=True, help="禁止非关键输出")
@click.option("--json", "-j", is_flag=True, help="JSON 格式输出（供脚本使用）")
@click.pass_context
def cli(ctx, quiet, json):
    """科室流转生态拓扑图 - 将科室间转科患者流建模为生态系统"""
    ctx.ensure_object(dict)
    ctx.obj["formatter"] = CLIFormatter(quiet=quiet, json_output=json)
    ctx.obj["quiet"] = quiet
    ctx.obj["json"] = json


@cli.command()
@click.option("--input", "-i", "input_file", required=True, help="转科数据文件路径 (CSV/JSON/Excel)")
@click.option("--format", "-f", "format_type", default="csv", help="数据格式 (csv/json/excel)")
@click.option("--metrics", is_flag=True, help="显示生态指标")
@click.option("--hospital", "-h", "hospital_id", default=None, help="院区 ID（不指定则分析所有院区）")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def analyze(ctx, input_file, format_type, metrics, hospital_id, verbose):
    """分析转科数据，构建生态网络"""
    formatter: CLIFormatter = ctx.obj["formatter"]

    formatter.info(f"正在加载数据: {input_file}")

    try:
        # 显示进度条
        with tqdm(total=5, desc="分析进度", unit="步", disable=formatter.quiet or formatter.json_output) as pbar:
            df = load_transfer_data(input_file)
            pbar.update(1)
            validate_data(df)

            # 按院区过滤
            available_hospitals = get_available_hospitals(df)
            if hospital_id and available_hospitals:
                if hospital_id not in available_hospitals:
                    formatter.error(f"院区 {hospital_id} 不存在，可用院区: {', '.join(available_hospitals)}")
                    sys.exit(1)
                df = filter_by_hospital(df, hospital_id)
                formatter.verbose(f"已过滤到院区: {hospital_id}", verbose)
            elif available_hospitals and not hospital_id:
                formatter.info(f"数据包含 {len(available_hospitals)} 个院区: {', '.join(available_hospitals)}")
                formatter.info("使用 --hospital 参数指定院区，或使用 --all 分析所有院区")

            formatter.verbose(f"加载了 {len(df)} 条转科记录", verbose)
            pbar.update(1)

            G = build_transfer_network(df)
            formatter.verbose(f"构建网络: {G.number_of_nodes()} 个科室, {G.number_of_edges()} 条流转关系", verbose)
            pbar.update(1)

            centrality_df = calculate_centrality(G)
            centrality_df = classify_ecological_niche(G, centrality_df)
            pbar.update(1)

        network_metrics = calculate_network_metrics(G)

        # 存储结果
        results = {
            "nodes": G.number_of_nodes(),
            "edges": G.number_of_edges(),
            "density": network_metrics["density"],
            "avg_clustering": network_metrics["avg_clustering"],
            "departments": {},
        }

        for _, row in centrality_df.iterrows():
            results["departments"][row["department"]] = {
                "in_degree": int(row["in_degree"]),
                "out_degree": int(row["out_degree"]),
                "pagerank": row["pagerank"],
                "ecological_niche": row["ecological_niche"],
            }

        formatter.json("analyze", results)

        if metrics and not formatter.json_output:
            click.echo("\n" + "=" * 50)
            click.echo(click.style("📊 生态指标报告", fg="cyan", bold=True))
            click.echo("=" * 50)
            click.echo(f"网络密度: {network_metrics['density']:.4f}")
            click.echo(f"平均路径长度: {network_metrics.get('avg_path_length', 'N/A')}")
            click.echo(f"聚类系数: {network_metrics['avg_clustering']:.4f}")

            click.echo("\n" + "=" * 50)
            click.echo(click.style("🏷️ 科室生态位分类", fg="cyan", bold=True))
            click.echo("=" * 50)
            for _, row in centrality_df.iterrows():
                niche_emoji = {"顶级捕食者": "🦁", "濒危物种": "🐼", "桥梁科室": "🌉", "普通科室": "📦"}.get(
                    row["ecological_niche"], "❓"
                )
                click.echo(
                    f"{niche_emoji} {row['department']}: {row['ecological_niche']} "
                    f"(入度={row['in_degree']}, 出度={row['out_degree']})"
                )

        # 导出网络数据
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        export_network_to_json(G, output_dir / "network.json")

        formatter.verbose(f"网络数据已保存到: {output_dir / 'network.json'}", verbose)

        formatter.success("分析完成!")
        formatter.output_json()

    except Exception as e:
        formatter.error(f"分析失败: {e}")
        sys.exit(1)


@cli.command()
@click.option("--input", "-i", "input_file", required=True, help="转科数据文件路径")
@click.option("--output", "-o", "output_dir", default="output", help="输出目录")
@click.option("--hospital", "-h", "hospital_id", default=None, help="院区 ID（不指定则分析所有院区）")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def visualize(ctx, input_file, output_dir, hospital_id, verbose):
    """生成可视化图表"""
    formatter: CLIFormatter = ctx.obj["formatter"]

    formatter.info(f"正在加载数据: {input_file}")

    try:
        with tqdm(total=4, desc="可视化进度", unit="步", disable=formatter.quiet or formatter.json_output) as pbar:
            df = load_transfer_data(input_file)
            pbar.update(1)
            validate_data(df)

            # 按院区过滤
            available_hospitals = get_available_hospitals(df)
            if hospital_id and available_hospitals:
                if hospital_id not in available_hospitals:
                    formatter.error(f"院区 {hospital_id} 不存在，可用院区: {', '.join(available_hospitals)}")
                    sys.exit(1)
                df = filter_by_hospital(df, hospital_id)
                formatter.verbose(f"已过滤到院区: {hospital_id}", verbose)

            G = build_transfer_network(df)
            pbar.update(1)

            centrality_df = calculate_centrality(G)
            centrality_df = classify_ecological_niche(G, centrality_df)
            pbar.update(1)

            formatter.verbose("正在生成可视化图表...", verbose)

            output_files = save_figures(centrality_df, G, output_dir, df=df)
            pbar.update(1)

        results = {"output_dir": output_dir, "files": {}}
        for name, path in output_files.items():
            results["files"][name] = str(path)

        formatter.json("visualize", results)

        if not formatter.json_output:
            formatter.success("可视化完成!")
            click.echo(f"图表已保存到目录: {output_dir}")
            for name, path in output_files.items():
                click.echo(f"   📊 {name}: {path}")

        formatter.output_json()

    except Exception as e:
        formatter.error(f"可视化失败: {e}")
        sys.exit(1)


@cli.command()
@click.option("--input", "-i", "input_file", required=True, help="转科数据文件路径")
@click.option("--output", "-o", "output_file", default="report.txt", help="报告输出文件")
@click.option("--api-key", "-k", help="OpenAI API Key (也可在 .env 中配置)")
@click.option("--hospital", "-h", "hospital_id", default=None, help="院区 ID（不指定则分析所有院区）")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def report(ctx, input_file, output_file, api_key, hospital_id, verbose):
    """生成 LLM 分析报告"""
    formatter: CLIFormatter = ctx.obj["formatter"]

    formatter.info(f"正在加载数据: {input_file}")

    try:
        with tqdm(total=6, desc="报告生成进度", unit="步", disable=formatter.quiet or formatter.json_output) as pbar:
            df = load_transfer_data(input_file)
            pbar.update(1)
            validate_data(df)

            # 按院区过滤
            available_hospitals = get_available_hospitals(df)
            if hospital_id and available_hospitals:
                if hospital_id not in available_hospitals:
                    formatter.error(f"院区 {hospital_id} 不存在，可用院区: {', '.join(available_hospitals)}")
                    sys.exit(1)
                df = filter_by_hospital(df, hospital_id)
                formatter.verbose(f"已过滤到院区: {hospital_id}", verbose)

            G = build_transfer_network(df)
            pbar.update(1)

            centrality_df = calculate_centrality(G)
            centrality_df = classify_ecological_niche(G, centrality_df)
            pbar.update(1)

            network_metrics = calculate_network_metrics(G)
            pbar.update(1)

            # 构建科室分类字典
            department_classification = {}
            for _, row in centrality_df.iterrows():
                department_classification[row["department"]] = {
                    "in_degree": int(row["in_degree"]),
                    "out_degree": int(row["out_degree"]),
                    "betweenness_centrality": row["betweenness_centrality"],
                    "pagerank": row["pagerank"],
                    "ecological_niche": row["ecological_niche"],
                }

            topology_data = generate_topology_json(G, centrality_df)
            prompt = build_analysis_prompt(network_metrics, topology_data, department_classification)
            pbar.update(1)

            formatter.verbose("正在调用 LLM API...", verbose)
            llm_response = call_llm_api(prompt, api_key)
            pbar.update(1)

        # 生成摘要
        summary = generate_executive_summary(network_metrics, department_classification)
        alerts = generate_department_alerts(department_classification)
        suggestions = generate_optimization_suggestions(network_metrics, department_classification)

        # 组装完整报告
        full_report = f"""
{"=" * 60}
科室流转生态分析报告
{"=" * 60}

{summary}

{"=" * 60}
异常科室预警
{"=" * 60}
"""
        for alert in alerts:
            full_report += f"\n[{alert['alert_type'].upper()}] {alert['department']}: {alert['message']}"

        full_report += f"\n\n{'=' * 60}\n优化建议\n{'=' * 60}\n"
        for i, suggestion in enumerate(suggestions, 1):
            full_report += f"\n{i}. {suggestion}"

        full_report += f"\n\n{'=' * 60}\nLLM 详细分析\n{'=' * 60}\n\n{llm_response}"

        # 输出报告
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(full_report)

        results = {"report_file": output_file, "summary": summary, "alerts": alerts, "suggestions": suggestions}
        formatter.json("report", results)

        formatter.success("报告生成完成!")
        if not formatter.json_output:
            click.echo(f"报告已保存到: {output_file}")

        formatter.output_json()

    except Exception as e:
        formatter.error(f"报告生成失败: {e}")
        sys.exit(1)


@cli.command()
@click.option("--host", default="127.0.0.1", help="服务地址")
@click.option("--port", default=8000, help="服务端口")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def serve(ctx, host, port, verbose):
    """启动 API 服务"""
    formatter: CLIFormatter = ctx.obj["formatter"]
    import uvicorn

    from ecosystem_mapper.api_server import app

    formatter.info(f"启动 API 服务: http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info" if verbose else "warning")


@cli.command()
@click.option("--input1", "-i1", "input_file1", required=True, help="第一个时段数据文件 (CSV/JSON/Excel)")
@click.option("--input2", "-i2", "input_file2", required=True, help="第二个时段数据文件 (CSV/JSON/Excel)")
@click.option("--output", "-o", "output_dir", default="output", help="输出目录")
@click.option("--period1", "-p1", default="Q1", help="第一时段标签（用于图表显示）")
@click.option("--period2", "-p2", default="Q2", help="第二时段标签（用于图表显示）")
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.pass_context
def compare(ctx, input_file1, input_file2, output_dir, period1, period2, verbose):
    """比较两个时段的科室流转网络差异，识别变化的科室"""
    formatter: CLIFormatter = ctx.obj["formatter"]

    formatter.info(f"正在加载第一时段数据: {input_file1}")
    formatter.info(f"正在加载第二时段数据: {input_file2}")

    try:
        import pandas as pd

        from ecosystem_mapper.data_loader import load_transfer_data, validate_data
        from ecosystem_mapper.network_builder import build_transfer_network

        with tqdm(total=6, desc="时段对比进度", unit="步", disable=formatter.quiet or formatter.json_output) as pbar:
            # 加载第一个时段数据
            df1 = load_transfer_data(input_file1)
            pbar.update(1)
            validate_data(df1)
            formatter.verbose(f"第一时段加载了 {len(df1)} 条转科记录", verbose)

            # 加载第二个时段数据
            df2 = load_transfer_data(input_file2)
            pbar.update(1)
            validate_data(df2)
            formatter.verbose(f"第二时段加载了 {len(df2)} 条转科记录", verbose)

            # 构建两个时段的网络
            G1 = build_transfer_network(df1)
            G2 = build_transfer_network(df2)
            pbar.update(1)
            formatter.verbose(f"网络1: {G1.number_of_nodes()} 个科室, {G1.number_of_edges()} 条流转关系", verbose)
            formatter.verbose(f"网络2: {G2.number_of_nodes()} 个科室, {G2.number_of_edges()} 条流转关系", verbose)

            # 计算中心性指标
            centrality1 = calculate_centrality(G1)
            centrality1 = classify_ecological_niche(G1, centrality1)
            centrality2 = calculate_centrality(G2)
            centrality2 = classify_ecological_niche(G2, centrality2)
            pbar.update(1)

            # 执行时段对比分析
            comparison_result = compare_temporal_changes(G1, G2, centrality1, centrality2)
            pbar.update(1)

            # 获取对比 DataFrame
            comparison_df = pd.DataFrame(comparison_result["department_comparison"])

            # 生成对比可视化图表
            formatter.verbose("正在生成对比可视化图表...", verbose)
            output_files = save_comparison_figures(
                comparison_df, output_dir, period1_label=period1, period2_label=period2
            )
            pbar.update(1)

        # 输出对比摘要
        summary = comparison_result["summary"]
        network_comparison = comparison_result["network_comparison"]

        results = {
            "period1": period1,
            "period2": period2,
            "summary": summary,
            "network_comparison": network_comparison,
            "departments": comparison_df[
                [
                    "department",
                    "in_degree_before",
                    "in_degree_after",
                    "out_degree_before",
                    "out_degree_after",
                    "total_flow_change",
                    "activity_status",
                    "niche_changed",
                ]
            ].to_dict("records"),
            "output_dir": output_dir,
            "files": {name: str(path) for name, path in output_files.items()},
        }
        formatter.json("compare", results)

        if not formatter.json_output:
            click.echo("\n" + "=" * 60)
            click.echo(click.style("📊 时段对比分析报告", fg="cyan", bold=True))
            click.echo("=" * 60)

            click.echo("\n📈 总体变化：")
            click.echo(f"   {period1} → {period2}")
            click.echo(f"   科室总数: {summary['departments_in_both']}")
            click.echo(f"   突然变活跃: {summary['departments_surge']} 个科室")
            click.echo(f"   突然沉寂: {summary['departments_decline']} 个科室")
            click.echo(f"   生态位变化: {summary['departments_niche_changed']} 个科室")

            if summary["max_surge_dept"]:
                click.echo(f"\n🔥 变化最大（变活跃）: {summary['max_surge_dept']} (+{summary['max_surge_value']:.0f})")
            if summary["max_decline_dept"]:
                click.echo(f"❄️ 变化最大（变沉寂）: {summary['max_decline_dept']} ({summary['max_decline_value']:.0f})")

            click.echo(f"\n📁 可视化图表已保存到: {output_dir}")
            for name, path in output_files.items():
                click.echo(f"   📊 {name}: {path}")

        formatter.success("时段对比分析完成!")
        formatter.output_json()

    except Exception as e:
        formatter.error(f"时段对比分析失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli(obj={})
