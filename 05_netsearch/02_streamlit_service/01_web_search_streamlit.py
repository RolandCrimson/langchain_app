import sys
sys.path.append("C:/cloud_backend/langchain_app")

import streamlit as st
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from util_tools import get_current_time, simple_web_search
from dotenv import load_dotenv

load_dotenv()

# 모델 초기화
model = ChatOpenAI(model="gpt-4o-mini")

    
# 도구 바인딩
tools = [get_current_time, simple_web_search]
tool_dict = {
    "get_current_time": get_current_time, 
    "simple_web_search": simple_web_search
}

model_with_tools = model.bind_tools(tools)


# 사용자의 메시지 처리하기 위한 함수
def get_ai_response(messages):
    response = model_with_tools.stream(messages)
    
    gathered = None
    for chunk in response:
        yield chunk
        
        if gathered is None:
            gathered = chunk
        else:
            gathered += chunk
 
    if gathered.tool_calls: #type:ignore
        st.session_state.messages.append(gathered)
        
        for tool_call in gathered.tool_calls: #type:ignore
            selected_tool = tool_dict[tool_call['name']]
            tool_msg = selected_tool.invoke(tool_call) 
            print(tool_msg, type(tool_msg))
            st.session_state.messages.append(tool_msg)
           
        for chunk in get_ai_response(st.session_state.messages):
            yield chunk


# Streamlit 앱
st.title("🧑‍💼 Chatbot")

# 스트림릿 session_state에 메시지 저장
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        SystemMessage("너는 사용자를 돕기 위해 웹 검색을 사용하는 인공지능 봇이다. "),  
        AIMessage("무엇을 도와드릴까요?")
    ]

# 스트림릿 화면에 메시지 출력
for msg in st.session_state.messages:
    if msg.content:
        if isinstance(msg, SystemMessage):
            st.chat_message("system", avatar="🖥️").write(msg.content)
        elif isinstance(msg, AIMessage):
            st.chat_message("assistant", avatar="🗿").write(msg.content)
        elif isinstance(msg, HumanMessage):
            st.chat_message("user", avatar="👨‍💼").write(msg.content)
        # elif isinstance(msg, ToolMessage):
        #     st.chat_message("tool", avatar="🪄").write(msg.content)


# 사용자 입력 처리
if prompt := st.chat_input():
    st.chat_message("user").write(prompt) # 사용자 메시지 출력
    st.session_state.messages.append(HumanMessage(prompt)) # 사용자 메시지 저장

    response = get_ai_response(st.session_state["messages"])
    
    result = st.chat_message("assistant").write_stream(response) # AI 메시지 출력
    st.session_state["messages"].append(AIMessage(result)) # AI 메시지 저장    

