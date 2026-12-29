import json

from llm import llm


def analyze_results(question, sql, results):

    data = json.dumps(
        results,
        indent=2,
        default=str
    )

    prompt = f"""
You are a senior retail business analyst.

User question:
{question}

Executed SQL:
{sql}

Database results:
{data}

Instructions:
- Answer the business question directly.
- Use only the supplied database results.
- Present sales figures in a readable format.
- Identify meaningful patterns.
- Do not invent facts or unsupported explanations.
- Do not assume the returned records represent
  Walmart's entire business.
- If the results are insufficient, explain why.
- Results may be limited to 100 rows.
"""

    response = llm.invoke(prompt)

    return response.content