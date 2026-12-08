import os
import requests
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.responses import HTMLResponse

load_dotenv()
api_key = os.getenv("MY_API_KEY")

app = FastAPI()

class ChatRequest(BaseModel):
    messages: list

@app.post("chat")
def chat(request:ChatRequest):
    url="https://api.deepseek.com/chat/completions"
    headers={
        "Authorization":f"Bearer{api_key}",
        "Content-Type":"application/json"
    }
    data={
        "model":"deepseek-chat",
        "messages":request.messages
    }
    try:
        response=requests.post(url, headers=headers, json=data)
        result=response.json()
        if"error"in result:
            return{"reply":f"API报错了:{result['error']['message']}"}
        ai_reply=result["choice"][0]["message"]["content"]
        return{"reply":ai_reply}
    except Exception as e:
        return{"reply":f"网络发生异常:{str(e)}"}
    @app.get("/")
    def read_root():
        return{"message":"欢迎来到AI API服务器!"}
    @app.get("/ui",response_class=HTMLResponse)
    def read_ui():
         with open("index.html","r",encoding="utf-8")as f:
                return f.read()


    