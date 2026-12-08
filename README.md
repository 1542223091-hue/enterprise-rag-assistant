# 🤖 企业级智能 RAG 私有知识库问答系统

基于 FastAPI + LangChain + 本地 BGE 模型构建的全栈 AI 问答系统，支持多文档上传、本地私有化向量计算及 SSE 流式问答。

## ✨ 技术亮点
- **本地化向量化**：使用 ModelScope 引入本地 `bge-small-zh-v1.5` 模型，替代云端 API，保障数据隐私且零成本。
- **多文档精准检索**：基于 ChromaDB 及 Metadata 标签过滤，实现多文档共存与定向隔离检索。
- **流式打字机效果**：后端基于 `httpx` 异步生成器 + `StreamingResponse`，前端基于 `ReadableStream` 实时渲染。
- **容器化部署**：手写 `Dockerfile`，解决 500MB+ PyTorch 跨平台依赖冲突，一键部署。

## 🛠️ 技术栈
- **后端**：Python, FastAPI, LangChain, ChromaDB
- **大模型**：DeepSeek API, 本地 BGE (HuggingFace)
- **前端**：HTML, JavaScript (Fetch API)
- **部署**：Docker

## 🚀 快速启动指南
1. 克隆仓库
2. 安装依赖：`pip install -r requirements.txt`
3. 配置环境变量：在根目录创建 `.env`，写入 `MY_API_KEY=你的DeepSeek密钥`
4. 运行服务：`uvicorn main:app --reload`
5. 浏览器访问 `http://127.0.0.1:8000/ui`
