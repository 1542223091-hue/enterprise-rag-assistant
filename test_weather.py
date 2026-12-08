import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("MY_API_KEY")
url = "https://api.deepseek.com/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

# ==========================================
# 1. 定义真实的查天气工具（助理的双手）
# ==========================================
def get_weather(city: str):
    """调用真实的第三方天气 API"""
    print(f"--- 正在请求 {city} 的真实天气 API ---")
    # 这是一个免费的公开 API
    weather_url = f"https://api.vvhan.com/api/weather?city={city}"
    try:
        res = requests.get(weather_url, timeout=5)
        data = res.json()
        if data.get("success"):
            # 提取核心天气信息
            info = data["info"]
            return f"{city}今日天气：{info['type']}，当前温度{info['temp']}℃，最高{info['max']}℃，最低{info['min']}℃。"
        else:
            return f"查询失败：没找到 {city} 的天气信息。"
    except Exception as e:
        return f"天气查询接口异常: {e}"

# ==========================================
# 2. 给大模型写“天气工具说明书”
# ==========================================
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的实时天气状况",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、广州"
                    }
                },
                "required": ["city"]
            }
        }
    }
]

# ==========================================
# 3. 开始对话
# ==========================================
# 测试问题：故意问两个城市，看大模型会不会连续调用
messages = [{"role": "user", "content": "北京今天天气怎么样？适合穿短袖吗？"}]

print("--- 第一轮请求：大模型思考中 ---")
data = {"model": "deepseek-chat", "messages": messages, "tools": tools}
response = requests.post(url, headers=headers, json=data)
result = response.json()

message_from_ai = result["choices"][0]["message"]

# ==========================================
# 4. 拦截并执行
# ==========================================
if message_from_ai.get("tool_calls"):
    print("\n!!! 大模型决定调用天气工具了 !!!")
    tool_call = message_from_ai["tool_calls"][0]
    function_name = tool_call["function"]["name"]
    arguments = json.loads(tool_call["function"]["arguments"])
    
    print(f"大模型请求调用: {function_name}")
    print(f"提取到的城市: {arguments['city']}")

    messages.append(message_from_ai)

    # ==========================================
    # 5. 本地执行工具
    # ==========================================
    if function_name == "get_weather":
        city = arguments["city"]
        # 调用我们上面写的真实函数
        tool_result = get_weather(city)
        print(f"--- 真实天气数据: {tool_result} ---")

        # ==========================================
        # 6. 把天气结果还给大模型
        # ==========================================
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call["id"],
            "content": tool_result
        })

        print("\n--- 第二轮请求：大模型根据天气数据生成回答 ---")
        data = {"model": "deepseek-chat", "messages": messages, "tools": tools}
        final_response = requests.post(url, headers=headers, json=data)
        final_result = final_response.json()

        final_answer = final_result["choices"][0]["message"]["content"]
        print("\n=== AI 的最终回答 ===")
        print(final_answer)
else:
    print("大模型直接回答了：", message_from_ai["content"])