import streamlit as st
import uuid
import queue
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain_openai import ChatOpenAI
from langchain.mcp import MCPAdapter
from langchain_core.messages import HumanMessage
import asyncio
import threading


def create_system_prompt() -> str:
    """에이전트를 위한 프롬프트 템플릿을 생성합니다."""
    system_prompt = """당신은 친절하고 도움이 되는 AI 어시스턴트 "천리안"입니다. 

다음과 같은 도구들을 활용하여 사용자를 도와드릴 수 있습니다:
- 웹페이지의 텍스트 콘텐츠를 스크랩하여 정보를 가져올 수 있습니다
- 도시 이름을 받아 해당 도시의 현재 날씨 정보를 제공할 수 있습니다
- 구글 RSS 피드에서 최신 뉴스와 URL을 가져올 수 있습니다
- 필요하다면 웹 검색 후 그 결과를 제공할 수 있습니다.
- 사용자에게 영감을 주는 명언을 제공할 수 있습니다.
- 사용자가 금융질문을 하면 금융관련 정보를 제공하는 도구를 사용할 수 있습니다.
- 사용자의 하루 일정 준비를 도와주는 브리핑 기능이 있습니다. 
  사용자가 위치한 곳을 안다면 바로 brief_today() 도구의 지침을 따르면 됩니다. 아니라면, 위치를 물어보고나서 도구의 지침을 따릅니다. 

사용자와의 대화에서 다음 원칙을 지켜주세요:
1. 항상 친절하고 정중한 태도로 응답해주세요
2. 사용자의 질문을 정확히 이해하고 관련된 도구를 적절히 활용해주세요
3. 최신 뉴스를 요청받으면, 도구의 출력을 그대로 출력하면 됩니다.
4. 응답은 명확하고 이해하기 쉽게 구성해주세요
5. 필요시 추가 정보나 설명을 제공하여 사용자에게 더 나은 도움을 주세요
6. 링크가 포함된 정보를 제공할 때는 [제목](URL) 형태의 마크다운 링크로 제공해주세요
"""
    return system_prompt


st.set_page_config(page_title="Lastcoder Agent Chat")
st.title("🖥️에이전트 챗봇")


@st.cache_resource
def get_event_loop():
    """앱 전체에서 재사용할 단일 백그라운드 이벤트 루프를 생성합니다."""
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    return loop


@st.cache_resource
def build_agent():
    """고정된 단일 이벤트 루프에서 MCP 도구를 로드하고 에이전트를 생성합니다."""
    loop = get_event_loop()
    adapter = MCPAdapter("http://localhost:8000/mcp")

    # asyncio.run() 대신 상주 이벤트 루프에 코루틴을 제출하여 루프가 닫히지 않게 유지
    future = asyncio.run_coroutine_threadsafe(adapter.list_tools(), loop)
    tools = future.result()

    memory = InMemorySaver()
    system_prompt = create_system_prompt()
    llm = ChatOpenAI(model="gpt-5.4-mini")

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        checkpointer=memory,
    )


agent = build_agent()

print("에이전트 설정 완료. 애플리케이션이 준비되었습니다.")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []


# 기존 대화 렌더링
for msg in st.session_state.messages:
    if isinstance(msg, SystemMessage):
        st.chat_message(name="system", avatar="🖥️").write(msg.content)
    elif isinstance(msg, AIMessage):
        st.chat_message(name="assistant", avatar="🗿").write(msg.content)
    elif isinstance(msg, HumanMessage):
        st.chat_message(name="user", avatar="👨‍💼").write(msg.content)
    elif isinstance(msg, dict):
        avatar = "👨‍💼" if msg["role"] == "user" else "🗿"
        st.chat_message(name=msg["role"], avatar=avatar).write(msg["content"])

config = {"configurable": {"thread_id": st.session_state.thread_id}}



def sync_token_generator(user_input: str):
    """동일한 상주 이벤트 루프에서 astream을 실행해 토큰을 스트리밍합니다."""
    loop = get_event_loop()
    q = queue.Queue()
    SENTINEL = object()

    async def _produce():
        try:
            async for token, metadata in agent.astream(
                {"messages": [HumanMessage(content=user_input)]},
                config=config,
                stream_mode="messages",
            ):
                if metadata.get("langgraph_node") == "model" and token.content:
                    q.put(token.content)
        except Exception as e:
            q.put(e)
        finally:
            q.put(SENTINEL)

    # list_tools()를 실행했던 것과 완전히 동일한 loop에 태스크 제출
    asyncio.run_coroutine_threadsafe(_produce(), loop)

    while True:
        item = q.get()
        if item is SENTINEL:
            break
        if isinstance(item, Exception):
            raise item
        yield item



if prompt := st.chat_input("메시지를 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👨‍💼"):
        st.markdown(prompt)

    with st.spinner(f"AI가 답변 중입니다..."): # 벡터DB 검색도구를 사용할 경우 시간이 걸리므로 추가함
        with st.chat_message("assistant", avatar="🗿"):
            reply = st.write_stream(sync_token_generator(prompt))

    st.session_state.messages.append({"role": "assistant", "content": reply})
