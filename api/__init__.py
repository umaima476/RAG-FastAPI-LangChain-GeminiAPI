from fastapi import FastAPI
from api.routers.chatbotrouters import router

def create_fastapi_app():
    app = FastAPI(title="Q/A LLM")
    app.include_router(router)
    return app
