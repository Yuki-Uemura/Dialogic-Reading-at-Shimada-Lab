"""
This is the main entry point for the backend application. It initializes the FastAPI app and sets up any necessary configurations or routes.
"""

from fastapi import FastAPI

from src.routers import data_analysis, sessions, users, vc_tts

app = FastAPI()

app.include_router(vc_tts.router)
app.include_router(data_analysis.router)
app.include_router(sessions.router)
app.include_router(users.router)