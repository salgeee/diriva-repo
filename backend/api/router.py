# back-end/api/router.py
from fastapi import APIRouter

from api.routes.auth import router as auth_router
from api.routes.instructors import router as instructors_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(instructors_router)
