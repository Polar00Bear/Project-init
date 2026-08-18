import { healthService } from "../services/healthService.js";

export const healthController = {
  async health(_req, res, next) {
    try {
      const status = await healthService.getStatus();
      res.json(status);
    } catch (error) {
      next(error);
    }
  },
};