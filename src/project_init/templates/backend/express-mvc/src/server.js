import { config } from "./config/index.js";
import { app } from "./app.js";

const { port } = config;

app.listen(port, () => {
  console.log(`{{ project_name }} listening on http://localhost:${port}`);
});