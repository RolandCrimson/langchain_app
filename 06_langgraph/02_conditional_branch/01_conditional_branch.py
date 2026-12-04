from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import random
from dotenv import load_dotenv

load_dotenv()

# 워크플로우 단계 정의
class UserReview:
    ANALYZE_EMOTION = "ANALYZE_EMOTION"
    POSITIVE_REVIEW = "POSITIVE_REVIEW"
    NEGATIVE_REVIEW = "NEGATIVE_REVIEW"
    NEUTRAL_REVIEW = "NEUTRAL_REVIEW"


class ReviewState(BaseModel):
    user_review: str = Field(default="", description="사용자 입력 영화평론")
    emotion: str = Field(default="", description="분석된 감정")
    review_point: float = Field(default=1.0, description="최종 포인트")


model = ChatOpenAI(model="gpt-4o-mini")


def analyze_emotion(state: ReviewState) -> Dict[str, Any]:
    review = state.user_review
    print(f"LLM 감정 분석 중: '{review}'")

    messages = [
        SystemMessage(
            content="당신은 영화 후기 감정 분석가입니다. 사용자의 메시지를 분석하여 'positive', 'negative', 'neutral' 중 하나로 감정을 분류해주세요. 답변은 반드시 하나의 단어만 출력하세요."
        ),
        HumanMessage(content=f"다음 후기의 감정을 분석해주세요: '{review}'"),
    ]

    response = model.invoke(messages)
    emotion = response.content.strip().lower()#type:ignore

    if emotion not in ["positive", "negative", "neutral"]:
        emotion = "neutral"

    print(f"LLM 감정 분석 결과: {emotion}")
    return {"emotion": emotion}


def generate_positive_point(state: ReviewState) -> Dict[str, Any]:
    point = [5.0, 4.5, 4.0]
    return {"review_point": random.choice(point)}


def generate_negative_point(state: ReviewState) -> Dict[str, Any]:
    point = [1.0, 1.5, 2.0]
    return {"review_point": random.choice(point)}


def generate_neutral_point(state: ReviewState) -> Dict[str, Any]:
    point = [2.5, 3.0, 3.5]
    return {"review_point": random.choice(point)}


# 조건부 분기 함수
def route_by_emotion(state: ReviewState) -> Literal["positive_review", "negative_review", "neutral_review"]:
    emotion = state.emotion
    print(f"라우팅: {emotion}")

    if emotion == "positive":
        return "positive_review"
    elif emotion == "negative":
        return "negative_review"
    else:
        return "neutral_review"


# 그래프 생성
def create_review_bot_graph():
    workflow = StateGraph(ReviewState)

    workflow.add_node(UserReview.ANALYZE_EMOTION, analyze_emotion)
    workflow.add_node(UserReview.POSITIVE_REVIEW, generate_positive_point)
    workflow.add_node(UserReview.NEGATIVE_REVIEW, generate_negative_point)
    workflow.add_node(UserReview.NEUTRAL_REVIEW, generate_neutral_point)

    # 워크플로우의 진입점 정의
    workflow.add_edge(START, UserReview.ANALYZE_EMOTION)

    # ⑧ 조건부 엣지 설정 - 동적 라우팅 구현
    workflow.add_conditional_edges(
        UserReview.ANALYZE_EMOTION,
        route_by_emotion,
        {
            "positive_review": UserReview.POSITIVE_REVIEW,
            "negative_review": UserReview.NEGATIVE_REVIEW,
            "neutral_review": UserReview.NEUTRAL_REVIEW,
        },
    )

    # ⑨ 종료 엣지 설정 - 각 응답 노드에서 워크플로우 종료
    workflow.add_edge(UserReview.POSITIVE_REVIEW, END)
    workflow.add_edge(UserReview.NEGATIVE_REVIEW, END)
    workflow.add_edge(UserReview.NEUTRAL_REVIEW, END)

    return workflow.compile()


def main():
    print("=== 후기 감정 분석 챗봇\n")
    app = create_review_bot_graph()

    review_cases = [
        "어울리지 않는 특수효과와 어처구니 없는 서사까지...",
        "예측할 수 없는 반전과 한 눈 팔 수 없는 특수효과가 좋았음",
        "적당한 반전과 어김없이 나오는 클리셰, 가족과 함께 볼 수 있는 영화",
    ]

    for i, review in enumerate(review_cases, 1):
        print(f"테스트 {i}: '{review}'")
        state = ReviewState(user_review=review)
        result = app.invoke(state)
        print(f"응답: {result['review_point']}\n")

    # 그래프
    mermaid_png = app.get_graph().draw_mermaid_png()
    with open("./06_langgraph/02_conditional_branch/01_conditional_branch.png", "wb") as f:
        f.write(mermaid_png)


if __name__ == "__main__":
    main()
