import os
from contextlib import asynccontextmanager
from typing import Annotated

import httpx2
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from analytics.engine import InvalidResponse, Operation, calculate
from analytics.generated.client import Client

Int32 = Annotated[int, Field(strict=True, ge=-(2**31), lt=2**31)]


class Input(BaseModel):
    a: Int32
    b: Int32


@asynccontextmanager
async def lifespan(app: FastAPI):
    with Client(
        base_url=os.getenv("ENGINE_URL", "http://127.0.0.1:8080"),
        timeout=httpx2.Timeout(3),
        httpx_args={"trust_env": False},
    ) as engine:
        app.state.engine = engine
        yield


app = FastAPI(lifespan=lifespan, title="Arithmetic gateway")


@app.get("/health")
def health():
    return {"status": "ok"}


def call(request: Request, op: Operation, body: Input) -> dict[str, int]:
    try:
        return {"value": calculate(request.app.state.engine, op, body.a, body.b)}
    except httpx2.TimeoutException as exc:
        raise HTTPException(504, "Engine timed out") from exc
    except httpx2.HTTPError as exc:
        raise HTTPException(503, "Engine unavailable") from exc
    except InvalidResponse as exc:
        raise HTTPException(502, "Bad Engine response") from exc


@app.post("/api/v1/add")
def add(request: Request, body: Input) -> dict[str, int]:
    return call(request, "add", body)


@app.post("/api/v1/multiply")
def multiply(request: Request, body: Input) -> dict[str, int]:
    return call(request, "multiply", body)
