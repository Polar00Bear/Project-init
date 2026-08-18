export const healthService = {
  async getStatus() {
    return { status: "ok", uptime: process.uptime() };
  },
};