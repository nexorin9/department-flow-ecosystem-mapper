#!/usr/bin/env node

import { Command } from 'commander';
import chalk from 'chalk';
import * as fs from 'fs';
import * as path from 'path';
import { ApiClient } from '../lib/api';
import { TransferRecord, DepartmentNode, EcosystemMetrics } from '../lib/types';

// 加载 .env 文件
const envPath = path.join(__dirname, '..', '..', '.env');
if (fs.existsSync(envPath)) {
  require('dotenv').config({ path: envPath });
}

interface CLIOptions {
  quiet?: boolean;
  json?: boolean;
}

const program = new Command();
const apiBaseUrl = process.env.API_BASE_URL || 'http://localhost:8000';
const apiClient = new ApiClient(apiBaseUrl);

// 全局选项
let globalOptions: CLIOptions = { quiet: false, json: false };

/**
 * 格式化输出信息
 */
function info(message: string) {
  if (!globalOptions.quiet && !globalOptions.json) {
    console.log(chalk.blue('ℹ️  ') + message);
  }
}

/**
 * 格式化输出成功
 */
function success(message: string) {
  if (!globalOptions.quiet) {
    console.log(chalk.green('✅ ') + message);
  }
}

/**
 * 格式化输出警告
 */
function warning(message: string) {
  if (!globalOptions.quiet) {
    console.log(chalk.yellow('⚠️  ') + message);
  }
}

/**
 * 格式化输出错误
 */
function error(message: string) {
  console.error(chalk.red('❌ ') + message);
}

/**
 * JSON 模式输出
 */
function outputJson(data: any) {
  if (globalOptions.json) {
    console.log(JSON.stringify(data, null, 2));
  }
}

program
  .name('dfm')
  .description('科室流转生态拓扑图 - CLI 工具')
  .version('1.0.0')
  .option('-q, --quiet', '禁止非关键输出')
  .option('-j, --json', 'JSON 格式输出（供脚本使用）');

/**
 * 上传转科数据
 */
program
  .command('upload')
  .description('上传转科数据到服务器')
  .requiredOption('-f, --file <path>', 'CSV/JSON 文件路径')
  .option('--format <type>', '文件格式 (csv/json/excel)', 'auto')
  .action(async (options) => {
    globalOptions = { quiet: program.opts().quiet, json: program.opts().json };

    try {
      info('正在上传转科数据...');
      if (!globalOptions.quiet && !globalOptions.json) {
        console.log(chalk.gray(`   文件: ${options.file}`));
      }

      const result = await apiClient.uploadTransferData(options.file);

      const outputData = {
        success: true,
        records_count: result.records_count
      };

      success('上传成功!');
      if (!globalOptions.json) {
        console.log(chalk.green(`   记录数: ${result.records_count}`));
      }
      outputJson(outputData);
    } catch (error: any) {
      error('上传失败: ' + error.message);
      outputJson({ success: false, error: error.message });
      process.exit(1);
    }
  });

/**
 * 触发生态分析
 */
program
  .command('analyze')
  .description('触发生态分析')
  .option('--time-window <days>', '时间窗口（天）', '30')
  .action(async (options) => {
    globalOptions = { quiet: program.opts().quiet, json: program.opts().json };

    try {
      info('正在触发生态分析...');
      if (!globalOptions.quiet && !globalOptions.json) {
        console.log(chalk.gray(`   时间窗口: ${options.timeWindow} 天`));
      }

      const result = await apiClient.triggerAnalysis(parseInt(options.timeWindow));

      const outputData = {
        success: true,
        num_nodes: result.num_nodes,
        num_edges: result.num_edges,
        density: result.density
      };

      success('分析完成!');
      if (!globalOptions.json) {
        console.log(chalk.green(`   网络节点数: ${result.num_nodes}`));
        console.log(chalk.green(`   网络边数: ${result.num_edges}`));
        console.log(chalk.green(`   网络密度: ${result.density.toFixed(4)}`));
      }
      outputJson(outputData);
    } catch (error: any) {
      error('分析失败: ' + error.message);
      outputJson({ success: false, error: error.message });
      process.exit(1);
    }
  });

/**
 * 获取拓扑图数据
 */
program
  .command('topology')
  .description('获取拓扑图数据')
  .option('-o, --output <path>', '输出文件路径 (JSON)', 'topology.json')
  .action(async (options) => {
    globalOptions = { quiet: program.opts().quiet, json: program.opts().json };

    try {
      info('正在获取拓扑图数据...');

      const topology = await apiClient.getTopology();
      fs.writeFileSync(options.output, JSON.stringify(topology, null, 2));

      const outputData = {
        success: true,
        output_file: options.output,
        nodes_count: topology.nodes?.length || 0,
        edges_count: topology.edges?.length || 0
      };

      success('拓扑图数据已保存!');
      if (!globalOptions.json) {
        console.log(chalk.green(`   文件: ${options.output}`));
      }
      outputJson(outputData);
    } catch (error: any) {
      error('获取失败: ' + error.message);
      outputJson({ success: false, error: error.message });
      process.exit(1);
    }
  });

/**
 * 获取 LLM 报告
 */
program
  .command('report')
  .description('获取 LLM 分析报告')
  .option('-o, --output <path>', '输出文件路径 (Markdown)', 'report.md')
  .action(async (options) => {
    globalOptions = { quiet: program.opts().quiet, json: program.opts().json };

    try {
      info('正在生成 LLM 报告...');

      const report = await apiClient.getReport();
      fs.writeFileSync(options.output, report.report);

      const outputData = {
        success: true,
        output_file: options.output,
        report_length: report.report.length
      };

      success('报告已生成!');
      if (!globalOptions.json) {
        console.log(chalk.green(`   文件: ${options.output}`));
      }
      outputJson(outputData);
    } catch (error: any) {
      error('生成失败: ' + error.message);
      outputJson({ success: false, error: error.message });
      process.exit(1);
    }
  });

/**
 * 查看帮助信息
 */
program
  .command('help')
  .description('显示帮助信息')
  .action(() => {
    program.help();
  });

// 解析命令行参数
program.parse(process.argv);

// 如果没有任何参数，显示帮助
if (process.argv.length === 2) {
  program.help();
}