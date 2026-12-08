import os
import io
import json
import uuid
import httpx
import tempfile
import chromadb
from typing import List
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.responses import HTMLResponse, StreamingResponse

# ====== LangChain 与 ModelScope 专属导入 ======
from modelscope import snapshot_download
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# ==========================================
# 1. 环境配置与初始化
# ==========================================
load_dotenv()
deepseek_key = os.getenv("MY_API_KEY")
app = FastAPI()

class ChatRequest(BaseModel):
    messages: list
    selected_file:str=""

# ==========================================
# 2. 初始化 LangChain 本地向量模型
# ==========================================
print("正在加载 LangChain 本地向量模型...")
# 使用 ModelScope 下载并获取准确的本地路径，防止路径写死报错
model_dir = snapshot_download('AI-ModelScope/bge-small-zh-v1.5', cache_dir='./models')
# 将真实路径传给 LangChain 的向量化组件
embeddings = HuggingFaceEmbeddings(model_name=model_dir)
print(f"模型加载完成！路径: {model_dir}")

# ==========================================
# 3. 初始化 Chroma 向量库 (LangChain 版)
# ==========================================
vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

# ==========================================
# 4. 文件上传接口 (基于 LangChain)
# ==========================================
@app.post("/upload")
async def upload_file(files: List[UploadFile] = File(...)):
    total_chunks = 0
    
    for file in files:
        if not file.filename.endswith(".pdf"):
            return {"message": f"文件 {file.filename} 格式错误，仅支持 PDF"}
        
        # LangChain 的 PyPDFLoader 需要真实的本地文件路径
        content = await file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
            temp_pdf.write(content)
            temp_path = temp_pdf.name
            
        try:
            # 1. 加载文档
            loader = PyPDFLoader(temp_path)
            documents = loader.load()
            
            # 2. 智能切片 (设置块大小和重叠)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                separators=["\n\n", "\n", "。", "！", "？", " ", ""]
            )
            chunks = text_splitter.split_documents(documents)
            
            # 3. 打标签并入库
            for chunk in chunks:
                chunk.metadata["source"] = file.filename
                
            vectorstore.add_documents(chunks)
            total_chunks += len(chunks)
            
        finally:
            # 清理临时文件
            os.remove(temp_path)
            
    return {"message": f"成功上传 {len(files)} 个文件，共存入 {total_chunks} 条知识块。"}


# ==========================================
# 5. 核心聊天接口 (RAG + 流式输出)
# ==========================================
@app.post("/chat")
async def chat(request: ChatRequest):
    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Authorization": f"Bearer {deepseek_key}",
        "Content-Type": "application/json"
    }

    # 提取用户最新问题
    user_question = ""
    for msg in reversed(request.messages):
        if msg["role"] == "user":
            user_question = msg["content"]
            break

    # 用 LangChain 检索
    best_chunk = "暂无相关资料"
    try:
        search_kwaegs = {"k": 1}  # 检索最近的 1 条知识块
        if request.selected_file:
            search_kwaegs["filter"] = {"source": request.selected_file}
        
        
        results = vectorstore.similarity_search(user_question, k=1)
        if results:
            best_chunk = results[0].page_content
    except Exception as e:
        print("LangChain 检索出错:", e)

    # 拼装提示词
    system_prompt = f"你是一个公司内部助手，请基于以下内部资料回答问题，不要编造：\n\n【内部资料】\n{best_chunk}"
    current_messages = list(request.messages)
    if len(current_messages) > 0:
        current_messages[0] = {"role": "system", "content": system_prompt}
    else:
        current_messages.insert(0, {"role": "system", "content": system_prompt})

    # 准备请求体，开启流式
    data = {
        "model": "deepseek-chat",
        "messages": current_messages,
        "stream": True 
    }

    # 异步流式生成器
    async def generate():
        async with httpx.AsyncClient() as client:
            async with client.stream("POST", url, headers=headers, json=data) as response:
                async for chunk in response.aiter_lines():
                    if chunk.startswith("data: "):
                        data_str = chunk[6:] 
                        if data_str == "[DONE]":
                            break 
                        try:
                            json_obj = json.loads(data_str)
                            content = json_obj["choices"][0]["delta"].get("content", "")
                            if content:
                                yield content 
                        except Exception:
                            pass 

    return StreamingResponse(generate(), media_type="text/event-stream")

# ==========================================
# 6. 前端页面路由
# ==========================================
@app.get("/")
def read_root():
    return {"message": "欢迎来到AI API服务器!"}

@app.get("/ui", response_class=HTMLResponse)
def read_ui():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()