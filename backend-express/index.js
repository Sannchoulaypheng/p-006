const express = require("express");

const app = express();
const PORT = process.env.PORT || 3000;
const FASTAPI_INTERNAL_URL =
  process.env.FASTAPI_INTERNAL_URL || "http://fastapi_service:8000/health";
const PHP_INTERNAL_URL =
  process.env.PHP_INTERNAL_URL || "http://php_service:80";

app.use(express.json());

// Enable CORS for local frontend -> backend requests
app.use((req, res, next) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
  if (req.method === "OPTIONS") {
    return res.sendStatus(204);
  }
  next();
});

async function checkInternalService(url) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 2000);
  try {
    const response = await fetch(url, { signal: controller.signal });
    return response.ok ? "connected" : `http_${response.status}`;
  } catch (err) {
    return `error: ${err.name || "unreachable"}`;
  } finally {
    clearTimeout(timeout);
  }
}

async function buildStatusPayload() {
  const [fastapiStatus, phpStatus] = await Promise.all([
    checkInternalService(FASTAPI_INTERNAL_URL),
    checkInternalService(PHP_INTERNAL_URL),
  ]);

  return {
    status: "ok",
    service: "express_service",
    network: "app-network",
    message: "Express backend is running",
    port: Number(PORT),
    internal_connectivity: {
      fastapi_service: fastapiStatus,
      php_service: phpStatus,
    },
  };
}

app.get("/", async (req, res) => {
  const payload = await buildStatusPayload();
  res.json(payload);
});

app.get("/health", async (req, res) => {
  const payload = await buildStatusPayload();
  res.json(payload);
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Express service listening on port ${PORT}`);
});
