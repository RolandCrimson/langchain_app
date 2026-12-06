from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel
import time
import random


# 노드 정의
class CleanNode:
    STEWARD = "steward"
    DISHWASHER = "dishwasher"
    WASHING_MACHINE = "washing_machine"
    ROBOT_VACUUM_CLEANER = "robot_vacuum_cleaner"
    AGGREGATOR = "aggregator"

   

# 상태 정의
class CleaningState(BaseModel):
    dishwasher: Dict[str, Any] = {}
    washing_machine: Dict[str, Any] = {}
    robot_vacuum_cleaner: Dict[str, Any] = {}
    cleaning_report: str = ""
    start_time: float = 0.0


# 집사 노드
def steward(state: CleaningState) -> Dict[str, Any]:
    print("청소 시작")
    return {"start_time": time.time()}


# 설거지
def dishwasher(state: CleaningState) -> Dict[str, Any]:
    print("식기 세척기 작동...")
    time.sleep(random.uniform(1.0, 2.0))

    dishwasher_info = {
        "condition": "설거지 정상 완료",
    }

    print("설거지가 완료되었습니다.")
    return {"dishwasher": dishwasher_info}


# 세탁기
def washing_machine(state: CleaningState) -> Dict[str, Any]:
    print("세탁기 작동...")
    time.sleep(random.uniform(1.5, 2.5))

    washing_machine_info = {
        "condition": "빨래 정상 완료",
    }

    print("빨래가 완료되었습니다.")
    return {"washing_machine": washing_machine_info}


# 로봇 청소기
def robot_vacuum_cleaner(state: CleaningState) -> Dict[str, Any]:
    print("로봇 청소기 작동...")
    time.sleep(random.uniform(2.0, 3.0))

    robot_vacuum_cleaner_info = {
        "condition": "청소기 정상 완료",
    }

    print("방과 거실 청소가 완료되었습니다.")
    return {"robot_vacuum_cleaner": robot_vacuum_cleaner_info}


# 청소 최종 집계
def aggregator(state: CleaningState) -> Dict[str, Any]:
    print("청소 결과 생성 중...")

    cleaning_time = time.time() - state.start_time

    report = f"""
청소결과 보고서
설거지: {state.dishwasher.get("condition", "N/A")}
빨래: {state.washing_machine.get("condition", "N/A")}
청소: {state.robot_vacuum_cleaner.get("condition", "N/A")}
총 청소 시간: {cleaning_time:.1f}초
"""

    print(f"청소결과 보고서 완료 ({cleaning_time:.1f}초)")
    return {"cleaning_report": report}


def create_graph():
    workflow = StateGraph(CleaningState)

    workflow.add_node(CleanNode.STEWARD, steward)
    workflow.add_node(CleanNode.DISHWASHER, dishwasher)
    workflow.add_node(CleanNode.WASHING_MACHINE, washing_machine)
    workflow.add_node(CleanNode.ROBOT_VACUUM_CLEANER, robot_vacuum_cleaner)
    workflow.add_node(CleanNode.AGGREGATOR, aggregator)

    workflow.add_edge(START, CleanNode.STEWARD)
    workflow.add_edge(CleanNode.STEWARD, CleanNode.DISHWASHER)
    workflow.add_edge(CleanNode.STEWARD, CleanNode.WASHING_MACHINE)
    workflow.add_edge(CleanNode.STEWARD, CleanNode.ROBOT_VACUUM_CLEANER)
    workflow.add_edge(CleanNode.DISHWASHER, CleanNode.AGGREGATOR)
    workflow.add_edge(CleanNode.WASHING_MACHINE, CleanNode.AGGREGATOR)
    workflow.add_edge(CleanNode.ROBOT_VACUUM_CLEANER, CleanNode.AGGREGATOR)
    workflow.add_edge(CleanNode.AGGREGATOR, END)

    return workflow.compile()


def main():
    app = create_graph()

    initial_state = CleaningState()

    print("병렬 실행 시작!")
    result = app.invoke(initial_state)  # ⑨ 워크플로우 실행

    print("\n최종 결과:")
    print(result["cleaning_report"])


if __name__ == "__main__":
    main()
