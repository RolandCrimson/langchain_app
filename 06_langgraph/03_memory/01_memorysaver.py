from typing import Dict, Any, Annotated
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from langgraph.graph.message import add_messages
from dotenv import load_dotenv

load_dotenv()

# 워크플로우 단계 정의
class ChatBotFlow:
    USET_CHAT = "USER_CHAT"


# class ChatState(BaseModel):
#     # add_messages를 사용하지 않으면 각 노드에서 상태값이 overwrite 됨
#     messages: Annotated[list, add_messages] = Field(default_factory=list, description="사용자 입력 메시지")


# MessagesState
# messages: Annotated[list[AnyMessage], add_messages]

model = ChatOpenAI(model="gpt-4o-mini")

SYSTEM_PROMPT = SystemMessage(
    content="당신은 금융 상담사입니다. 모든 질문에 최선을 다해 답변하십시오."
)

def chatting(state: MessagesState) -> Dict[str, Any]:
    messages_with_system = [SYSTEM_PROMPT] + state["messages"]
    response = model.invoke(messages_with_system)
    return {"messages": [response]}


def create_chatbot_graph():
    checkpointer = InMemorySaver()

    workflow = StateGraph(MessagesState)

    workflow.add_node(ChatBotFlow.USET_CHAT, chatting)
    workflow.add_edge(START, ChatBotFlow.USET_CHAT)
    workflow.add_edge(ChatBotFlow.USET_CHAT, END)

    return workflow.compile(checkpointer=checkpointer)


def main():
    print("=== InMemorySaver 챗봇 ===\n")

    app = create_chatbot_graph()
    thread_id = "user_01"
    config = {"configurable": {"thread_id": thread_id}}

    while True:
        try:
            user_input = input("사용자: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n대화를 종료합니다.")
            break

        if not user_input:
            continue

        if user_input.lower() in {"exit", "quit", "q", "종료"}:
            print("대화를 종료합니다.")
            break

        result = app.invoke(
            {"messages": [{"role": "user", "content": user_input}]},#type:ignore
            config=config, #type:ignore
        )
        ai_message = result["messages"][-1]
        print(f"AI: {ai_message.content}\n")

if __name__ == "__main__":
    main()
