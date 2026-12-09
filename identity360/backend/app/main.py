"""Identity360 FastAPI application entrypoint."""

from __future__ import annotations

import asyncio
import os
import uuid
from contextlib import asynccontextmanager

from app.api.routes import _engine, router
from app.core.logging import configure_logging, correlation_id_ctx
from app.db.models import ProvisioningJobModel, get_engine_and_sessionmaker, init_db
from app.workflows.reconciliation_engine import ReconciliationEngine
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

logger = configure_logging()


def _run_iga_scheduled_cycle() -> None:
    _, factory = get_engine_and_sessionmaker()
    with factory() as db:
        _engine().expire_temporary_assignments(db)
        failed = db.query(ProvisioningJobModel).filter(ProvisioningJobModel.status == "failed").limit(5).all()
        for job in failed:
            if job.attempts < 3:
                try:
                    _engine().retry_provisioning_job(db, str(job.job_id), actor="iga-retry-scheduler")
                except (RuntimeError, ValueError, OSError) as exc:
                    logger.warning("Scheduled provisioning retry failed for %s: %s", job.job_id, exc)
        ReconciliationEngine().run_reconciliation(db, actor="iga-reconcile-scheduler")


async def _iga_scheduler_loop() -> None:
    await asyncio.sleep(5)
    while True:
        try:
            await asyncio.to_thread(_run_iga_scheduled_cycle)
        except Exception as exc:  # noqa: BLE001 — background scheduler boundary keeps loop alive
            logger.warning("IGA scheduled governance cycle warning: %s", exc)
        await asyncio.sleep(120)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    task = None
    if not os.getenv("PYTEST_CURRENT_TEST"):
        task = asyncio.create_task(_iga_scheduler_loop())
    logger.info("Identity360 API initialized")
    try:
        yield
    finally:
        if task:
            task.cancel()


app = FastAPI(
    title="Identity360 — Enterprise IGA API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "https://iga.nexora.test",
        "https://identityforge.nexora.test",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    cid = request.headers.get("X-IdentityForge-Correlation-Id", str(uuid.uuid4()))
    token = correlation_id_ctx.set(cid)
    try:
        response = await call_next(request)
        response.headers["X-IdentityForge-Correlation-Id"] = cid
        return response
    finally:
        correlation_id_ctx.reset(token)


app.include_router(router)
