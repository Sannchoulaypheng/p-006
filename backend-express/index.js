const express = require("express");

const app = express();
const PORT = process.env.PORT || 3000;

app.get("/", (req, res) => {
  res.json({
    status: "ok",
    service: "express_service",
    message: "Express backend is running",
    port: Number(PORT),
  });
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Express service listening on port ${PORT}`);
});
