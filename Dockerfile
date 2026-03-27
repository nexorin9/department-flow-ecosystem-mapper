# Department Flow Ecosystem Mapper - Dockerfile
# 基于 python:3.11-slim 安装 Node.js，构建统一容器

FROM python:3.11-slim

# 安装 Node.js 18.x
RUN apt-get update && apt-get install -y curl && \
    curl -fsSL https://deb.nodesource.com/setup_18.x | bash - && \
    apt-get install -y nodejs && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY package*.json ./
COPY tsconfig.json ./
COPY bin/ ./bin/
COPY lib/ ./lib/

# 安装 Node.js 依赖
RUN npm install && npm run build

# 复制 Python 源码
COPY src/ ./src/
COPY requirements.txt ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制静态资源
COPY templates/ ./templates/
COPY data/ ./data/
COPY buymeacoffee.png ./

# 创建 output 目录
RUN mkdir -p /app/output

# 暴露端口
EXPOSE 8000

# 环境变量
ENV PYTHONPATH=/app/src
ENV API_BASE_URL=http://localhost:8000

# 启动命令：默认启动 API 服务
CMD ["python", "-m", "uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]