"""Main router that registers all API modules."""

from fastapi import APIRouter

from src.api.modules.chat.router import chat_router

api_router = APIRouter()

api_router.include_router(chat_router, prefix="/chat", tags=["chat"])
