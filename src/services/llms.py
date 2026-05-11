# from langchain_google_genai import ChatGoogleGenerativeAI

# llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash-lite",
#                                        temperature=0.2, # bajo porque queremos respuestas fieles y no creativas
#                                        max_tokens=256, # bajamos porque sino tenemos timeout error
#                                        max_retries=3,
#                                        timeout=120
#                                        )

from langchain_openai import ChatOpenAI
from src.config import LLM_MODEL

llm = ChatOpenAI(
    model=LLM_MODEL,
    temperature=0.2,
    max_tokens=256,
    timeout=30,
    max_retries=3,
)
