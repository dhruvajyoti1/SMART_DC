import mongoose from "mongoose";

const simulationLogSchema = new mongoose.Schema(
  {
    timestamp: { type: Date, required: true },
    totalPowerKwh: { type: Number },
    forecastedTotalPowerKwh: { type: Number, required: true },
    anomalyStatus: { type: String, enum: ["normal", "FAILURE"], required: true },
    anomalyProbability: { type: Number, required: true, min: 0, max: 1 },
    position: { type: Number, required: true },
    pue: { type: Number },
    itLoadKwh: { type: Number },
    coolingLoadKwh: { type: Number },
    supportLoadKwh: { type: Number },
    serverInletTempC: { type: Number },
    chilledWaterTempC: { type: Number },
  },
  { timestamps: true }
);

simulationLogSchema.index({ createdAt: -1 });

export default mongoose.model("SimulationLog", simulationLogSchema);
