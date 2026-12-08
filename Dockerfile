# 1. 基础镜像：使用官方轻量级的 Python 3.11 环境
FROM python:3.11-slim

# 2. 设置工作目录
WORKDIR /app

# 3. 复制依赖清单并安装（使用清华源加速）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://repo.huaweicloud.com/repository/pypi/simple --timeout 300

# 4. 把当前目录的所有代码复制到容器的 /app 里
COPY . .

# 5. 暴露容器端口
EXPOSE 8000

# 6. 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]