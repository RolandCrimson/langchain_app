from tavily import TavilyClient
from state import NewsState


class NewsCollectorAgent:
    """뉴스를 수집하는 에이전트"""

    def collect_news(self, state: NewsState) -> NewsState:
        """Tavily 검색을 통해 최신 뉴스를 수집합니다."""
        print("--- 뉴스 수집 시작 ---")

        client = TavilyClient()

        content = client.search(
            query="오늘의 주요 뉴스",  
            search_depth="advanced",
            time_range="day",
            include_raw_content=True,
            max_results=30
        )["results"]
        print("--- 뉴스 수집 종료 ---")

        state.raw_news = content

        return state
