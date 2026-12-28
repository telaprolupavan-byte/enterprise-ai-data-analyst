from llm import llm
from schema_tools import build_sql_prompt

question = input("Enter your business question: ")

prompt = build_sql_prompt(question)

response = llm.invoke(prompt)

print(response.content)