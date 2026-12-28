"""Aggregates all v1 API routers."""

from fastapi import APIRouter

from app.api.v1.endpoints import admin, auth, cms, health, metasearch, profile, rag, schemes

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(schemes.router)
api_router.include_router(cms.router)
api_router.include_router(rag.router)
api_router.include_router(metasearch.router)
api_router.include_router(admin.router)
