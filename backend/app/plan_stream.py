"""Stream candidate geometry without delaying the planner for animation."""

import asyncio
import json
import logging
import time
from queue import Queue, Empty
from threading import Event, Thread
from fastapi.responses import StreamingResponse
from .midland import plan_midland
from .optimization.selection import choose
from .models import OptimizationSettings
from .models import PlanResponse


def stream_plan(scenario, rig, settings=None):
    settings = OptimizationSettings.model_validate(settings or {}).model_dump()
    messages = Queue()
    cancelled = Event()

    def send(message):
        # Encode off the ASGI event loop, including the detailed final report.
        messages.put(json.dumps(message, allow_nan=False) + "\n")

    def run():
        last = 0.0
        pending = []
        phase = "Direct approaches"
        latest_count, latest_candidates = 0, []

        def sample(points, limit):
            stride = max(1, (len(points) + limit - 1) // limit)
            selected = points[::stride]
            if selected[-1] is not points[-1]:
                selected.append(points[-1])
            return [{k: p[k] for k in ("east", "north", "depth")} for p in selected]

        def candidate(count, points, stage):
            nonlocal phase, last
            if cancelled.is_set():
                raise InterruptedError()
            if phase != stage:
                last = 0.0
            phase = stage

        def artifact(value):
            if cancelled.is_set():
                raise InterruptedError()
            pending.append(value)

        def progress(count, candidates):
            nonlocal last, latest_count, latest_candidates
            if cancelled.is_set():
                raise InterruptedError()
            latest_count, latest_candidates = count, candidates
            now = time.monotonic()
            if now - last < 0.2:
                return
            last = now
            paths = []
            if candidates:
                _, winners, _ = choose(candidates, settings)
                by_id = {r["id"]: r for r in candidates}
                for category, route_id in winners.items():
                    route = by_id[route_id]
                    paths.append(
                        dict(
                            category=category,
                            id=route["id"],
                            points=sample(route["points"], 240),
                        )
                    )
            send(
                dict(
                    type="progress",
                    checked=count,
                    feasible=len(candidates),
                    paths=paths,
                    candidates=list(pending),
                    phase=phase,
                )
            )
            pending.clear()

        try:
            result = plan_midland(
                scenario,
                rig,
                progress,
                on_candidate=candidate,
                settings=settings,
                on_artifact=artifact,
            )
            if not cancelled.is_set():
                last = 0.0
                progress(latest_count, latest_candidates)
                send(
                    dict(
                        type="result",
                        plan=PlanResponse.model_validate(result).model_dump(),
                    )
                )
        except InterruptedError:
            pass
        except Exception as exc:
            if not isinstance(exc, ValueError):
                logging.exception("Streaming planner failed")
            send(
                dict(
                    type="error",
                    message=(
                        str(exc)
                        if isinstance(exc, ValueError)
                        else "Planning failed; please retry."
                    ),
                )
            )
        finally:
            messages.put(None)

    async def events():
        worker = Thread(target=run, daemon=True)
        worker.start()
        try:
            yield json.dumps(
                dict(
                    type="progress",
                    checked=0,
                    feasible=0,
                    paths=[],
                    candidates=[],
                    phase="Starting search",
                )
            ) + "\n"
            while True:
                try:
                    item = messages.get_nowait()
                except Empty:
                    await asyncio.sleep(0.03)
                    continue
                if item is None:
                    break
                yield item
        finally:
            cancelled.set()

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
