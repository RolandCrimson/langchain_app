from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field
import random

# 가위 바위 보 정의
class RockPaperScissors:
    ROCK = "Rock"
    PAPER = "Paper"
    SCISSORS = "Scissors"
    MAX_LOSE = 5


# 노드 정의
class RpsNode:
    GAME_SETUP = "GameSetup"
    USER_TURN = "UserTurn"
    CHECK_RESULT = "CheckResult"

# 그래프 상태 정의
class RpsGameState(BaseModel):
    computer_shoot: str = Field(default=RockPaperScissors.ROCK, description="컴퓨터 선택")
    user_shoot: str = Field(default=RockPaperScissors.ROCK, description="사용자 선택")
    wins: int = Field(default=0, description="사용자의 승리 횟수")
    lossess: int = Field(default=0, description="사용자의 패배 횟수")
    game_status: str = Field(default="playing", description="게임 상태")
    response: str = Field(default="", description="응답 메시지")


# 게임 설정 노드
def game_setup(state: RpsGameState) -> Dict[str, Any]:

    # 상태 업데이트
    message = "가위 바위 보 중 하나를 선택하세요.  최대 5번 지면 종료됩니다."
    print(message)
    return {
        "game_status": "playing",
        "response": message,
        "wins": 0,
        "lossess": 0,
    }


# 사용자 선택
def user_turn(state: RpsGameState) -> Dict[str, Any]:
    select = input("""입력 :
    1. 가위
    2. 바위
    3. 보
    4. quit\n""")

    if select == "1":
        user_shoot = RockPaperScissors.SCISSORS
    elif select == "2":
        user_shoot = RockPaperScissors.ROCK
    elif select == "3":
        user_shoot = RockPaperScissors.PAPER
    else:
        return {"game_status": "end"}

    rps_selections = [RockPaperScissors.ROCK, RockPaperScissors.PAPER, RockPaperScissors.SCISSORS]
    computer_shoot = random.choice(rps_selections)
    return {
        "game_status": "playing",
        "computer_shoot": computer_shoot,
        "user_shoot": user_shoot,
    }


def determine_outcome(user: str, computer: str) -> Literal["won", "lose"]:
    outcome = ""
    if user == RockPaperScissors.ROCK:
        if computer == RockPaperScissors.SCISSORS:
            outcome = "won"
        elif computer == RockPaperScissors.PAPER:
            outcome = "lose"
        else:
            outcome = "tie"
    elif user == RockPaperScissors.PAPER:
        if computer == RockPaperScissors.SCISSORS:
            outcome = "lose"
        elif computer == RockPaperScissors.PAPER:
            outcome = "tie"
        else:
            outcome = "won"
    else:
        if computer == RockPaperScissors.SCISSORS:
            outcome = "tie"
        elif computer == RockPaperScissors.PAPER:
            outcome = "won"
        else:
            outcome = "lose"

    return outcome

# 결과 확인 노드
def check_result(state: RpsGameState) -> Dict[str, Any]:

    if state.game_status == "end":
        message = "사용자의 선택으로 게임을 종료합니다."
        print(message)
        return {"game_status": state.game_status, "response": message}

    
    computer_shoot = state.computer_shoot
    user_shoot = state.user_shoot
    wins = state.wins
    lossess = state.lossess
    outcome = determine_outcome(user_shoot, computer_shoot)

    if outcome == "won":
        wins += 1
        message = f"당신의 선택: {user_shoot}, 컴퓨터의 선택: {computer_shoot} -> 당신이 이겼습니다."
    elif outcome == "lose":
        lossess += 1
        message = f"당신의 선택: {user_shoot}, 컴퓨터의 선택: {computer_shoot} -> 당신이 졌습니다."
    else:
        message = f"당신의 선택: {user_shoot}, 컴퓨터의 선택: {computer_shoot} 비겼습니다."

    print(message)

    if lossess >= RockPaperScissors.MAX_LOSE:
      game_status = "end"
      response = f"5번 패배했기에 게임을 종료합니다. 당신의 최고 승리 기록은 {wins}번 입니다."
    else:
      game_status = "playing"
      response = f"당신의 현재 승리는 {wins}번, 패배는 {lossess}번 입니다."

    print(response)
    return {"game_status": game_status,
            "response": response,
            "wins": wins,
            "lossess": lossess,
          }
    


# 조건부 분기 함수
def route_game(state: RpsGameState) -> Literal["continue", "end"]:
    print(f"분기 검사: 상태={state.game_status}, 패배 수={state.lossess}")
    if state.game_status == "playing":
        return "continue"
    else:
        return "end"


# 루프 워크플로우 그래프 생성
def create_rps_game_graph():
    # StateGraph 초기화 - 상태 스키마 지정
    workflow = StateGraph(RpsGameState)

    # 노드 생성
    workflow.add_node(RpsNode.GAME_SETUP, game_setup)
    workflow.add_node(RpsNode.USER_TURN, user_turn)
    workflow.add_node(RpsNode.CHECK_RESULT, check_result)

    # 선형 엣지 설정 - 기본 실행 흐름
    workflow.add_edge(START, RpsNode.GAME_SETUP)
    workflow.add_edge(RpsNode.GAME_SETUP, RpsNode.USER_TURN)
    workflow.add_edge(RpsNode.USER_TURN, RpsNode.CHECK_RESULT)

    # 조건부 엣지
    workflow.add_conditional_edges(
        RpsNode.CHECK_RESULT,  # 소스 노드
        route_game,  # 분기 함수
        {
            "continue": RpsNode.USER_TURN,
            "end": END,  # 게임 종료
        },
    )

    # 그래프 컴파일 - 실행 가능한 앱으로 변환
    return workflow.compile()


def main():

    app = create_rps_game_graph()

    # 그래프 실행 - 초기 상태로 시작
    initial_state = RpsGameState()
    result = app.invoke(initial_state)

    print("=" * 30)
    print(f"최종 결과: {result['response']}")
    print(f"게임 상태: {result['game_status']}")
    print(f"승리 횟수: {result['wins']}회")
    print(f"패배 횟수: {result['lossess']}회")
    print("=" * 30)

    # 그래프 구조 출력
    try:
        mermaid_png = app.get_graph().draw_mermaid_png()
        with open("./06_langgraph/04_loop/01_rps_game.png", "wb") as f:
            f.write(mermaid_png)
    except Exception as e:
        print(f"그래프 출력 실패: {e}")


if __name__ == "__main__":
    main()
