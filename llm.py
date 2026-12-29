import os
import settings  # noqa: F401
from langchain_groq import ChatGroq

llm = ChatGroq(
    model=os.environ["GROQ_MODEL"],
    temperature=0
)