"""
Automated API tests for the SmartDC-Energy FastAPI ML Microservice.
Uses httpx.ASGITransport with unittest.IsolatedAsyncioTestCase (compatible with unittest and pytest).
"""
import os
import sys
import unittest
import httpx

ML_SERVICE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ML_SERVICE_DIR not in sys.path:
    sys.path.insert(0, ML_SERVICE_DIR)

from main import app  # noqa: E402

SAMPLE_FORECAST_FEATURES = {
    "ambient_temp_c": 22.5,
    "relative_humidity_pct": 45.0,
    "chilled_water_temp_c": 12.0,
    "server_inlet_temp_c": 24.0,
    "under_floor_pressure_pa": 12.5,
    "hour": 12,
    "day_of_week": 2,
    "month": 6,
    "is_weekend": 0,
    "hour_sin": 0.0,
    "hour_cos": -1.0,
    "month_sin": 0.0,
    "month_cos": -1.0,
    "weekend_energy_kwh": 0.0,
    "midnight_energy_kwh": 9600.0,
    "lag_1h": 9650.0,
    "lag_6h": 9500.0,
    "lag_12h": 9400.0,
    "lag_24h": 9600.0,
    "lag_48h": 9550.0,
    "lag_168h": 9700.0,
    "roll_mean_6h": 9600.0,
    "roll_std_6h": 120.0,
    "roll_mean_24h": 9550.0,
    "roll_std_24h": 150.0,
}

SAMPLE_ANOMALY_FEATURES = {
    "ambient_temp_c": 22.5,
    "relative_humidity_pct": 45.0,
    "chilled_water_temp_c": 12.0,
    "server_inlet_temp_c": 24.0,
    "under_floor_pressure_pa": 12.5,
    "it_load_kwh": 8500.0,
    "cooling_load_kwh": 1200.0,
    "support_load_kwh": 50.0,
    "total_power_kwh": 9750.0,
    "pue": 1.15,
    "hour_sin": 0.0,
    "hour_cos": -1.0,
    "month_sin": 0.0,
    "month_cos": -1.0,
    "is_weekend": 0,
}


class TestMLServiceAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://testserver")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_health_check_returns_200(self):
        res = await self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    async def test_predict_forecast_valid_payload(self):
        res = await self.client.post("/predict/forecast", json=SAMPLE_FORECAST_FEATURES)
        self.assertEqual(res.status_code, 200)
        val = res.json()["forecasted_total_power_kwh"]
        self.assertTrue(5000 <= val <= 15000)

    async def test_predict_anomaly_nominal_and_high_risk(self):
        res_nom = await self.client.post("/predict/anomaly", json=SAMPLE_ANOMALY_FEATURES)
        self.assertEqual(res_nom.status_code, 200)
        self.assertIn("anomaly_status", res_nom.json())
        self.assertIn("anomaly_probability", res_nom.json())

        high_risk = {**SAMPLE_ANOMALY_FEATURES, "total_power_kwh": 10600.0, "server_inlet_temp_c": 31.0, "pue": 1.40}
        res_trip = await self.client.post("/predict/anomaly", json=high_risk)
        self.assertEqual(res_trip.status_code, 200)
        self.assertEqual(res_trip.json()["anomaly_status"], "FAILURE")
        self.assertGreaterEqual(res_trip.json()["anomaly_probability"], 0.45)

    async def test_predict_combined_valid_payload(self):
        res = await self.client.post(
            "/predict/combined",
            json={
                "forecast_features": SAMPLE_FORECAST_FEATURES,
                "anomaly_features": SAMPLE_ANOMALY_FEATURES,
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("forecasted_total_power_kwh", body)
        self.assertIn("anomaly_status", body)
        self.assertIn("anomaly_probability", body)

    async def test_predict_combined_rejects_missing_fields_with_422(self):
        res = await self.client.post("/predict/combined", json={"forecast_features": {}})
        self.assertEqual(res.status_code, 422)

    async def test_predict_forecast_rejects_non_numeric_with_422(self):
        bad_payload = {**SAMPLE_FORECAST_FEATURES, "ambient_temp_c": "hot"}
        res = await self.client.post("/predict/forecast", json=bad_payload)
        self.assertEqual(res.status_code, 422)

    async def test_simulation_status_and_tick(self):
        status_res = await self.client.get("/simulation/status")
        self.assertEqual(status_res.status_code, 200)
        self.assertGreater(status_res.json()["total_ticks"], 0)

        tick_res = await self.client.get("/simulation/tick")
        self.assertEqual(tick_res.status_code, 200)
        self.assertIn("forecasted_total_power_kwh", tick_res.json())
        self.assertIn("anomaly_probability", tick_res.json())

    async def test_analytics_summary_returns_metrics(self):
        res = await self.client.get("/analytics/summary")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("forecast", body)
        self.assertIn("anomaly", body)


if __name__ == "__main__":
    unittest.main()
