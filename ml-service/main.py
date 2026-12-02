"""
FastAPI app entry point. Run with:
    uvicorn main:app --reload --port 8000
Then visit http://localhost:8000/docs for the interactive Swagger UI.
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Importing model_loader here (indirectly, via the routers) triggers the
# one-time model load BEFORE the app starts accepting requests.
from routers import forecast, anomaly, combined, simulation, analytics
import inference_service as svc
import model_loader as ml


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    A model that loads without error can still be silently broken --
    run one known prediction and confirm it lands in a realistic range
    before declaring the service ready.
    """
    sample_row = ml.forecast_test_data["X_test"].iloc[0].to_dict()
    prediction = svc.predict_forecast(sample_row)
    if not (5000 <= prediction <= 15000):
        raise RuntimeError(
            f"Startup sanity check FAILED: forecast model produced {prediction}, "
            f"outside the realistic 5000-15000 kWh range. Model may be corrupted."
        )
    print(f"Startup sanity check passed (sample prediction: {prediction} kWh)")
    yield


app = FastAPI(title="SmartDC-Energy ML Service", version="1.0", lifespan=lifespan)

cors_origins_env = os.environ.get("CORS_ORIGIN", "")
cors_origins = [o.strip() for o in cors_origins_env.split(",") if o.strip()] or [
    "http://localhost:3000",
    "http://localhost:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(forecast.router, tags=["forecast"])
app.include_router(anomaly.router, tags=["anomaly"])
app.include_router(combined.router, tags=["combined"])
app.include_router(simulation.router, tags=["simulation"])
app.include_router(analytics.router, tags=["analytics"])


@app.get("/")
def health_check():
    return {"status": "ok", "service": "SmartDC-Energy ML Service"}
