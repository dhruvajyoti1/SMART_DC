/**
 * Rate limiting middleware using express-rate-limit.
 *
 * Protects resource-heavy ML inference endpoints from being overwhelmed
 * by excessive requests (accidental polling loops, bot abuse, etc.).
 *
 * Two tiers:
 *   apiLimiter      — generous default for all /api routes (1000 req / 15 min per IP)
 *   inferenceLimiter — stricter limit for ML inference routes (120 req / 15 min per IP)
 */
import rateLimit from "express-rate-limit";

/**
 * General API rate limiter.
 * Applied to all /api/* routes in app.js.
 */
export const apiLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 1000,                // allows continuous 3s SCADA polling (~300/15m) + UI/analytics requests
  standardHeaders: true,    // Return rate limit info in RateLimit-* headers
  legacyHeaders: false,     // Disable X-RateLimit-* headers
  message: {
    error: "Too many requests",
    detail: "Rate limit exceeded. Please try again later.",
  },
});

/**
 * Stricter limiter for manual ML inference endpoints (What-If Simulation).
 * Each ML prediction triggers a Python model inference.
 */
export const inferenceLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 120,                 // 120 manual inference requests per 15 min per IP
  standardHeaders: true,
  legacyHeaders: false,
  message: {
    error: "Inference rate limit exceeded",
    detail: "ML model inference is resource-intensive. Please slow down requests.",
  },
});
