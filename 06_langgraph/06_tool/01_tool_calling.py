import sys

sys.path.append("C:/cloud_backend/langchain_app")
# sys.path.append("D:/source/ai/langchain_app")

from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langchain.chat_models import init_chat_model
from util_tools import get_current_time, get_yf_stock_history, simple_web_search, get_weather
import math
from dotenv import load_dotenv

load_dotenv()


# 노드 정의
class UserToolCall:
    CALL_MODEL = "CallModel"
    TOOLS = "Tools"


# MessagesState
# messages: Annotated[list[AnyMessage], add_messages]

def should_continue(state: MessagesState):
    print("\n--- 도구 사용 분기 결정 ---\n")
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        print(f"결정: 도구 호출 필요 ({len(last_message.tool_calls)}개)")
        return "tools"
    else:
        print("결정: 최종 LLM 응답으로 종료")
        return "end"


def create_call_model_function(model_with_tools):
    """model_with_tools를 가지는 클로저 call_model 함수를 반환하는 함수"""

    def call_model(state: MessagesState):
        """LLM을 호출하여 응답을 생성하는 노드 함수"""
        last_message = state["messages"][-1]
        # 도구 실행 결과를 받았는지, 아니면 사용자 질문을 받았는지에 따라 분기
        if isinstance(last_message, ToolMessage):
            print("\n--- 모델 호출 (도구 결과 기반) ---")
            print(f"입력(도구 결과): {last_message.content[:300]}...")
        else:
            print("\n--- 모델 호출 (사용자 질문 기반) ---")
            print(f"입력(사용자 메시지): {last_message.content}")

        # 모델을 호출하여 다음 행동을 결정하게 함
        response = model_with_tools.invoke(state["messages"])

        # 모델의 결정에 따라 로그 출력
        if response.tool_calls:
            print(f"모델의 판단: 도구 호출 -> {response.tool_calls}")
        else:
            print(f"모델의 판단: 최종 답변 생성 -> {response.content}")

        return {"messages": [response]}

    return call_model


def create_graph(model_with_tools, tool_node):
    """LLM 워크플로우 그래프 생성"""
    workflow = StateGraph(MessagesState)

    call_model = create_call_model_function(model_with_tools)
    workflow.add_node(UserToolCall.CALL_MODEL, call_model)
    workflow.add_node(UserToolCall.TOOLS, tool_node)

    workflow.add_edge(START, UserToolCall.CALL_MODEL)
    workflow.add_conditional_edges(
        UserToolCall.CALL_MODEL,
        should_continue,
        {
            "tools": UserToolCall.TOOLS,
            "end": END
        },
    )
    workflow.add_edge(UserToolCall.TOOLS, UserToolCall.CALL_MODEL)

    return workflow.compile()


def llm_tool_call(query: str, model_with_tools, tool_node):
    """하나의 질문에 대해 전체 LLM 워크플로우를 실행하고 로그를 출력합니다."""
    print(f"질문: {query}")
    print("-" * 50)

    # LLM 기반 워크플로우 생성
    app = create_graph(model_with_tools, tool_node)

    # 워크플로우 실행
    app.invoke({"messages": [HumanMessage(content=query)]})

    # 최종 응답은 call_model 노드의 로그에서 출력됩니다.
    print("-" * 50)
    print("처리 완료")
    print("=" * 50 + "\n")


def main():
    print("=== LangGraph ToolNode 예제 (LLM 기반) ===\n")

    tools = [get_current_time, get_yf_stock_history, simple_web_search, get_weather]
    tool_node = ToolNode(tools)
    #ChatOpenAI(model="gpt-4o-mini") 대신 init_chat_model 사요할 수 있음
    model = init_chat_model("gpt-5.4-mini", model_provider="openai")
    model_with_tools = model.bind_tools(tools)

    test_queries = [
        # "마이크론테크놀로지는 한달 전에 비해 주가가 올랐나 내렸나?",
        # "서울 날씨를 알려줘",
        "지금 뉴욕은 몇시야?",
        "가장 최근 정치 소식을 검색해서 알려줘",
    ]

    print("\nLLM 기반 도구 호출 시작:")
    for query in test_queries:
        try:
            llm_tool_call(query, model_with_tools, tool_node)
        except Exception as e:
            print(f"'{query}' 처리 중 오류 발생: {e}")
            print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
