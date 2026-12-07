import sys

# sys.path.append("C:/cloud_backend/langchain_app")
sys.path.append("D:/source/ai/langchain_app")

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langchain.chat_models import init_chat_model
from typing import Literal
from util_tools import get_weather, get_yf_stock_history
from dotenv import load_dotenv

load_dotenv()

class AgentNode:
    GENERAL_AGENT = "general_agent"
    WEATHER_AGENT = "weather_expert"
    STOCK_AGENT = "stock_expert"


# 기상 전문가 서브그래프 생성
def create_weather_agent():
    """날씨 관련 질문을 처리하는 전문가 서브그래프를 생성합니다."""
    tools = [get_weather]
    model = init_chat_model("gpt-5-mini", model_provider="openai").bind_tools(tools)
    tool_node = ToolNode(tools)

    def call_model(state: MessagesState):
        return {"messages": [model.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("call_model", call_model)
    graph.add_node("tool_node", tool_node)

    graph.add_edge(START, "call_model")
    graph.add_conditional_edges(
        "call_model",
        lambda s: "tool_node" if s["messages"][-1].tool_calls else END,
        {
            "tool_node": "tool_node",
            END: END
        },
    )
    graph.add_edge("tool_node", "call_model")
    return graph.compile()


def create_stock_agent():
    """주식 관련 질문을 처리하는 전문가 서브그래프를 생성합니다."""
    tools = [get_yf_stock_history]
    model = init_chat_model("gpt-5-mini", model_provider="openai").bind_tools(tools)
    tool_node = ToolNode(tools)

    def call_model(state: MessagesState):
        return {"messages": [model.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("call_model", call_model)
    graph.add_node("tool_node", tool_node)

    graph.add_edge(START, "call_model")
    graph.add_conditional_edges(
        "call_model",
        lambda s: "tool_node" if s["messages"][-1].tool_calls else END,
        {
            "tool_node": "tool_node",
            END: END
        },
    )
    graph.add_edge("tool_node", "call_model")
    return graph.compile()


def router(state: MessagesState) -> Literal["weather_expert", "stock_expert", "general_agent"]:
    query = state["messages"][-1].content.lower()
    if "날씨" in query or "기온" in query:
        print("라우팅 결정: 기상 전문가에게 위임")
        return "weather_expert"
    elif "주식" in query or "주가" in query or "증권" in query:
        print("라우팅 결정: 주식 전문가에게 위임")
        return "stock_expert"
    print("라우팅 결정: 일반 에이전트가 처리")
    return "general_agent"


# 메인 그래프 생성
def create_main_agent(weather_subgraph, stock_subgraph):
    """질문을 라우팅하고 처리하는 메인 에이전트 그래프를 생성합니다."""
    main_model = init_chat_model("gpt-5-mini", model_provider="openai")

    workflow = StateGraph(MessagesState)
    workflow.add_node(
        AgentNode.GENERAL_AGENT, lambda s: {"messages": [main_model.invoke(s["messages"])]}
    )
    workflow.add_node(AgentNode.WEATHER_AGENT, weather_subgraph)
    workflow.add_node(AgentNode.STOCK_AGENT, stock_subgraph)
    workflow.add_conditional_edges(
        START,
        router,
        {
            "weather_expert": AgentNode.WEATHER_AGENT,
            "stock_expert": AgentNode.STOCK_AGENT,
            "general_agent": AgentNode.GENERAL_AGENT,
        },
    )
    workflow.add_edge(AgentNode.GENERAL_AGENT, END)
    workflow.add_edge(AgentNode.WEATHER_AGENT, END)
    workflow.add_edge(AgentNode.STOCK_AGENT, END)
    return workflow.compile()


def main():
    print("=== LangGraph 서브그래프 ===\n")
    weather_agent = create_weather_agent()
    stock_agent = create_stock_agent()
    main_agent = create_main_agent(weather_agent, stock_agent)

    main_graph_image = main_agent.get_graph(xray=True).draw_mermaid_png()
    with open("./06_langgraph/08_subgraph/main_agent_graph.png", "wb") as f:
        f.write(main_graph_image)

    queries = ["인천 날씨 어때?", "하이닉스의 주가가 얼마야?", "인간의 평균 수명이 얼마야?"]
    for query in queries:
        print(f"\n--- 질문: {query} ---")
        result = main_agent.invoke({"messages": [HumanMessage(content=query)]})
        print(f"최종 답변: {result['messages'][-1].content}")
        print("-" * 20)


if __name__ == "__main__":
    main()
