/**
 * API 客户端
 * 调用 Python FastAPI 后端
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import * as fs from 'fs';
import * as path from 'path';
import {
  UploadResponse,
  AnalysisResponse,
  TopologyData,
  LLMReport,
  ApiError
} from './types';

export class ApiClient {
  private client: AxiosInstance;
  private baseUrl: string;

  constructor(baseUrl: string = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * 检查 API 服务是否可用
   */
  async healthCheck(): Promise<boolean> {
    try {
      await this.client.get('/health');
      return true;
    } catch {
      return false;
    }
  }

  /**
   * 上传转科数据
   * @param filePath CSV/JSON/Excel 文件路径
   */
  async uploadTransferData(filePath: string): Promise<UploadResponse> {
    if (!fs.existsSync(filePath)) {
      throw new Error(`文件不存在: ${filePath}`);
    }

    const ext = path.extname(filePath).toLowerCase();
    let format: string;

    switch (ext) {
      case '.csv':
        format = 'csv';
        break;
      case '.json':
        format = 'json';
        break;
      case '.xlsx':
      case '.xls':
        format = 'excel';
        break;
      default:
        throw new Error(`不支持的文件格式: ${ext}`);
    }

    // 读取文件内容（不指定编码，返回 Buffer）
    const fileBuffer = fs.readFileSync(filePath);

    // 根据格式构建请求
    let data: any;
    if (format === 'csv' || format === 'excel') {
      data = new FormData();
      const contentType = format === 'csv' ? 'text/csv' : 'application/vnd.ms-excel';
      const blob = new Blob([fileBuffer], { type: contentType });
      data.append('file', blob, path.basename(filePath));
    } else {
      data = { content: fileBuffer.toString('utf-8'), format };
    }

    try {
      // Use /api/transfer/upload-file for file uploads, /api/transfer/upload for JSON
      const endpoint = (format === 'csv' || format === 'excel')
        ? '/api/transfer/upload-file'
        : '/api/transfer/upload';
      const response = await this.client.post<UploadResponse>(
        endpoint,
        data,
        {
          headers: (format === 'csv' || format === 'excel')
            ? { 'Content-Type': 'multipart/form-data' }
            : { 'Content-Type': 'application/json' },
        }
      );
      return response.data;
    } catch (error) {
      this.handleError(error, '上传转科数据失败');
    }
  }

  /**
   * 触发生态分析
   * @param timeWindow 时间窗口（天）
   */
  async triggerAnalysis(timeWindow: number = 30): Promise<AnalysisResponse> {
    try {
      const response = await this.client.post<AnalysisResponse>(
        '/api/ecology/analyze',
        { time_window: timeWindow }
      );
      return response.data;
    } catch (error) {
      this.handleError(error, '触发生态分析失败');
    }
  }

  /**
   * 获取拓扑图数据
   */
  async getTopology(): Promise<TopologyData> {
    try {
      const response = await this.client.get<TopologyData>(
        '/api/ecology/topology'
      );
      return response.data;
    } catch (error) {
      this.handleError(error, '获取拓扑图数据失败');
    }
  }

  /**
   * 获取 LLM 分析报告
   */
  async getReport(): Promise<LLMReport> {
    try {
      const response = await this.client.get<LLMReport>(
        '/api/ecology/report'
      );
      return response.data;
    } catch (error) {
      this.handleError(error, '获取 LLM 报告失败');
    }
  }

  /**
   * 处理 API 错误
   */
  private handleError(error: unknown, defaultMessage: string): never {
    if (axios.isAxiosError(error)) {
      const axiosError = error as AxiosError<ApiError>;
      if (axiosError.response?.data?.error) {
        throw new Error(axiosError.response.data.error);
      }
      if (axiosError.message) {
        throw new Error(`${defaultMessage}: ${axiosError.message}`);
      }
    }
    throw new Error(defaultMessage);
  }
}

// 导出默认实例
export default new ApiClient();
