from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field


# 워크플로우 단계 정의
class Performance:
    BUYING_TICKET = "BUYING_TICKET"
    REVIEW = "REVIEW"


# 그래프 상태 정의
class GraphState(BaseModel):
    title: str = Field(default="", description="공연 제목")
    ticket: str = Field(default="", description="티켓 정보")
    review_message: str = Field(default="", description="관람 후기")


# 첫번째 노드 함수
def buy_ticket(state: GraphState) -> Dict[str, Any]:
    title = state.title or "아무거나"
    ticket = f"공연 제목 - {title} S석 5만원!"
    print(f"[generate_performance] 티켓 정보 생성: {ticket}")
    return {"ticket": ticket}


# 두 번째 노드
def make_review(state: GraphState) -> Dict[str, Any]:
    ticket = state.ticket
    review_message = f"{state.title} 공연은 최고입니다."

    print(f"[make_review] 최종 후기: {review_message}")

    return {"review_message": review_message}


# 그래프 생성
def create_perform_graph():
    performance = StateGraph(GraphState)

    # 노드 추가
    performance.add_node(Performance.BUYING_TICKET, buy_ticket)
    performance.add_node(Performance.REVIEW, make_review)

    # 시작점 설정
    performance.add_edge(START, Performance.BUYING_TICKET)

    # 엣지 추가 (노드 간 연결)
    performance.add_edge(Performance.BUYING_TICKET, Performance.REVIEW)
    performance.add_edge(Performance.REVIEW, END)

    # 그래프 컴파일
    app = performance.compile()

    return app


def main():
    print("=== Performance 랭그래프 ===\n")
    app = create_perform_graph()

    initial_state = GraphState(title="죽여주는이야기", greeting="", processed_message="")
    print("초기 상태:", initial_state.model_dump())
    print("\n--- 그래프 실행 시작 ---")

    # 그래프 실행
    final_state = app.invoke(initial_state)

    print("--- 그래프 실행 종료 ---\n")
    print("최종 상태:", final_state)
    print(f"\n결과 메시지: {final_state['review_message']}")
    # ⑥ ASCII로 그래프 출력
    result = app.get_graph().draw_ascii()
    print(result)

    # ⑦ Mermaid로 그래프 이미지 생성
    result = app.get_graph().draw_mermaid_png()

    with open("./performance_langgraph.png", "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
