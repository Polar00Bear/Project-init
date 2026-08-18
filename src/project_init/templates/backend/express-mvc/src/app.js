import "dotenv/config";
import express from "express";
import cors from "cors";
import { config } from "./config/index.js";
import { routes } from "./routes/index.js";
import { errorHandler } from "./middlewares/errorHandler.js";

export function createApp() {
  const app = express();

  app.use(cors());
  app.use(express.json());

  app.get("/", (_req, res) => {
    res.json({ name: "{{ project_name }}", status: "ok" });
  });

  app.use("/api", routes);

  app.use(errorHandler);

  return app;
}

export const app = createApp();