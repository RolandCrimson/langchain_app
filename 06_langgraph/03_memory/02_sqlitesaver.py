# pip install langgraph-checkpoint-sqlite

from typing import Annotated, Any, Dict
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph, MessagesState
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

load_dotenv()


# 워크플로우 단계 정의
class ChatBotFlow:
    USER_CHAT = "USER_CHAT"


# 대화 상태 정의 (add_messages로 메시지 누적)
# class ChatState(BaseModel):
#     messages: Annotated[list, add_messages] = Field(
#         default_factory=list, description="대화 메시지 목록"
#     )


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


# 외부에서 생성된 checkpointer를 주입받도록 수정
def create_chatbot_graph(checkpointer: SqliteSaver):
    workflow = StateGraph(MessagesState)

    workflow.add_node(ChatBotFlow.USER_CHAT, chatting)
    workflow.add_edge(START, ChatBotFlow.USER_CHAT)
    workflow.add_edge(ChatBotFlow.USER_CHAT, END)

    return workflow.compile(checkpointer=checkpointer)


def main():
    print("=== SqliteSaver 금융 상담 챗봇 ===\n")

    # 프로그램이 종료되어도 chat_history.db 파일에 대화 내역이 영구 저장됩니다.
    with SqliteSaver.from_conn_string("./06_langgraph/03_memory/chat_history.db") as checkpointer:
        app = create_chatbot_graph(checkpointer)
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
                {"messages": [{"role": "user", "content": user_input}]},  # type: ignore
                config=config,  # type: ignore
            )
            ai_message = result["messages"][-1]
            print(f"AI: {ai_message.content}\n")


if __name__ == "__main__":
    main()
