from typing import Literal
import logging
import secrets
import re
from .terrain import generate_scenario
from .midland import scenario as midland_scenario, ID as MIDLAND_ID
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from .models import PlanRequest, PlanResponse, ScenarioResponse
from .planner import plan
from .scenario import load_scenario

app = FastAPI(
    title="Well Planning API",
    version="1.0.0",
    description="Deterministic synthetic trajectory comparison. Not operational engineering software.",
)


@app.middleware("http")
async def limit_body(request: Request, call_next):
    if request.method == "POST":
        data = bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data) > 4096:
                return JSONResponse(
                    status_code=413, content={"detail": "Request exceeds 4096 bytes"}
                )
        request._body = bytes(data)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Do not echo nonfinite inputs into JSON (NaN/Infinity are not JSON numbers).
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]}
                for e in exc.errors()
            ]
        },
    )


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/scenarios/default", response_model=ScenarioResponse)
def scenario():
    return load_scenario()


@app.get("/api/v1/scenarios/generated", response_model=ScenarioResponse)
def generated_scenario(seed: int | None = Query(default=None, ge=0, lt=2**31)):
    return JSONResponse(
        content=ScenarioResponse.model_validate(
            generate_scenario(seed if seed is not None else secrets.randbelow(2**31))
        ).model_dump(),
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/v1/scenarios/midland", response_model=ScenarioResponse)
def midland(
    seed: int = Query(default=0, ge=0, lt=2**31),
    shape: Literal["rolling", "ridges", "flat"] = "rolling",
):
    return midland_scenario(seed, shape)


@app.post("/api/v1/plans", response_model=PlanResponse)
def create_plan(request: PlanRequest, http_request: Request):
    match = re.fullmatch(r"terrain-v1-(\d{1,10})", request.scenarioId)
    scenario = (
        generate_scenario(int(match[1]))
        if match and int(match[1]) < 2**31
        else load_scenario()
    )
    midland_match = re.fullmatch(
        re.escape(MIDLAND_ID) + r"-(rolling|ridges|flat)-(\d{1,10})", request.scenarioId
    )
    if request.scenarioId == MIDLAND_ID:
        scenario = midland_scenario()
    elif midland_match and int(midland_match[2]) < 2**31:
        scenario = midland_scenario(int(midland_match[2]), midland_match[1])
    if request.scenarioId != scenario["id"]:
        raise HTTPException(404, "Unknown scenario ID")
    if "application/x-ndjson" in http_request.headers.get("accept", "") and scenario[
        "id"
    ].startswith(MIDLAND_ID):
        from .plan_stream import stream_plan

        return stream_plan(
            scenario,
            request.rig.model_dump(),
            request.settings.model_dump() if request.settings else None,
        )
    try:
        if scenario["id"].startswith(MIDLAND_ID):
            from .midland import plan_midland

            return plan_midland(
                scenario,
                request.rig.model_dump(),
                settings=request.settings.model_dump() if request.settings else None,
            )
        return plan(scenario, request.rig.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception:
        logging.exception("Planning failed")
        raise HTTPException(500, "Planning failed; retry or check server logs")
