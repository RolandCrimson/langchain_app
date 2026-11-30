import sys
sys.path.append("C:/cloud_backend/langchain_app")

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.history import RunnableWithMessageHistory
from memory_history import get_session_history
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

load_dotenv()



persist_directory = 'C:/cloud_backend/langchain_app/04_RAG/chroma_finance'

embedding = OpenAIEmbeddings(model='text-embedding-3-large')


vectorstore = Chroma(		
    persist_directory=persist_directory, 
    embedding_function=embedding
)

retriever = vectorstore.as_retriever(k=3)

model = ChatOpenAI(model="gpt-4o-mini")


# 문서 형식 변환 함수 정의
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)



template = """당신은 금융 상담사입니다. 다음 정보를 바탕으로 사용자의 질문에 답변해주세요.

컨텍스트: {context}
"""

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", template),
        ("placeholder", "{chat_history}"),  # 이전 대화 이력
        ("human", "{input}"),  # 사용자의 새로운 질문
    ]
)

chain = (
    RunnablePassthrough.assign( # 입력 딕셔너리의 기존 키와 값을 유지하면서 새로운 키(context)를 추가하기 위해 사용함 
        context=lambda x: format_docs(retriever.invoke(x["input"]))
    )
    | prompt | model | StrOutputParser()
)
chain_with_message_history = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",  # 입력 메시지의 키 설정
    history_messages_key="chat_history",  # 대화 이력의 키 설정
)