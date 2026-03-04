import time
import logging
from typing import Any, Dict, List

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi import Response
from pydantic import BaseModel, Field
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Histogram, Counter

from observability.otel import setup_otel
from opentelemetry import trace

from graph import build_graph

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent")

app = FastAPI(title="Agent Service (FastAPI + LangGraph + RAG + OTel)")

# Prometheus metrics (minimal)
AGENT_REQUEST_LATENCY = Histogram("agent_request_latency_seconds", "Agent request latency in seconds")
AGENT_ERROR_TOTAL = Counter("agent_error_total", "Total agent errors")
GUARD_BLOCK_TOTAL = Counter("agent_guard_block_total", "Total requests blocked by input guard")

tracer = setup_otel(app)
graph = build_graph()


class AgentRequest(BaseModel):
    customer_id: str = Field(..., alias="customer_id")
    profile: Dict[str, Any] = {}
    transactions: List[Dict[str, Any]] = []


class AgentResponse(BaseModel):
    answer: str
    justification: Dict[str, Any]


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/v1/agent/invoke", response_model=AgentResponse)
def invoke(req: AgentRequest):
    payload = req.model_dump(by_alias=True)
    customer_id = payload.get("customer_id", "")
    question = (payload.get("profile") or {}).get("question", "") or ""

    start = time.time()
    request_id = req.model_dump().get("request_id", None)

    # Create a span for the whole request (FastAPI already has spans; this adds a business span)
    with tracer.start_as_current_span("agent.invoke") as span:
        span.set_attribute("customer.id", customer_id)
        span.set_attribute("question.len", len(question))

        try:
            result = graph.invoke({
                "customer_id": customer_id,
                "question": question,
                "payload": payload,
            })

            # lightweight counters for guards
            if result.get("blocked"):
                GUARD_BLOCK_TOTAL.inc()

            return AgentResponse(
                answer=result.get("answer", "") or "",
                justification=result.get("justification", {}) or {},
            )

        except Exception as e:
            AGENT_ERROR_TOTAL.inc()
            span.record_exception(e)
            span.set_status(trace.status.Status(trace.status.StatusCode.ERROR, str(e)))
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            AGENT_REQUEST_LATENCY.observe(time.time() - start)
