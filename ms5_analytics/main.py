import os
from fastapi import FastAPI
from dotenv import load_dotenv
from routers import analytics

load_dotenv()

app = FastAPI(
    title="MS5 Analytics API",
    description="Consultas analiticas sobre la plataforma ReadMe via AWS Athena",
    version="1.0.0",
)

app.include_router(analytics.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "ms5-analytics"}