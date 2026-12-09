"""ZeroTrust IAM FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from app.api.routes_apps import router as apps_router
from app.api.routes_auth import router as auth_router
from app.api.routes_scim import router as scim_router
from app.db.models import init_db
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="ZeroTrust IAM — Enterprise SSO & ABAC API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3002",
        "https://portal.nexora.test",
        "https://identityforge.nexora.test",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(scim_router)
app.include_router(apps_router)
