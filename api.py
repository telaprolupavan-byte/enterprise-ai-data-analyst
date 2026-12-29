import os
import secrets

from dotenv import load_dotenv

from fastapi import Depends
from fastapi.security import APIKeyHeader

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from langchain_core.messages import (
    HumanMessage,
    SystemMessage
)

from graph_workflow import build_agent_graph

# Load .env explicitly. override=True makes .env the single source of truth,
# so a stale value exported in the shell cannot silently win (caused the 401).
load_dotenv(override=True)


app = FastAPI(
    title="Enterprise AI Data Analyst",
    version="1.0.0"
)



api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(
    api_key: str | None = Depends(api_key_header)
):

    expected_key = os.getenv("ANALYTICS_API_KEY")

    if not expected_key:

        raise HTTPException(
            status_code=503,
            detail="API security not configured: ANALYTICS_API_KEY is not set on the server."
        )

    if not api_key or not secrets.compare_digest(
        api_key.encode(),
        expected_key.encode()
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "APIKey"}
        )


class AnalysisRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=1000
    )


class AnalysisResponse(BaseModel):

    answer: str


@app.get("/health")
def health_check():

    return {"status": "healthy"}


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    dependencies=[Depends(verify_api_key)]
)
def analyze(request: AnalysisRequest):

    password = os.getenv("WALMART_DB_PASSWORD")

    if not password:

        raise HTTPException(
            status_code=503,
            detail="Database configuration unavailable: WALMART_DB_PASSWORD is not set on the server."
        )

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    try:

        graph = build_agent_graph(password)

        result = graph.invoke(
            {
                "messages": [
                    SystemMessage(
                        content="You are an enterprise AI data analyst. "
                                "Use database tools for business data. "
                                "Do not invent information. "
                                "Call dependent tools one at a time."
                    ),
                    HumanMessage(content=question)
                ]
            },
            config={
                "recursion_limit": 12,
                "max_concurrency": 1
            }
        )

        return AnalysisResponse(
            answer=result["messages"][-1].content
        )

    except Exception as error:

        print("Analysis error:", type(error).__name__)

        raise HTTPException(
            status_code=502,
            detail="Unable to complete the analysis."
        )