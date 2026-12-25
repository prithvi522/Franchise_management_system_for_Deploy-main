const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const frontendPath = path.resolve(__dirname, "..", "frontend", "shorat-connect");
const viteCli = path.join(frontendPath, "node_modules", "vite", "bin", "vite.js");

if (!fs.existsSync(viteCli)) {
  console.error("Frontend dependencies are missing. Run npm install in frontend/shorat-connect first.");
  process.exit(1);
}

const server = spawn(process.execPath, [viteCli, "--host", "127.0.0.1"], {
  cwd: frontendPath,
  stdio: "inherit",
});

server.on("error", (error) => {
  console.error("Could not start the frontend:", error.message);
  process.exit(1);
});

server.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 0);
});
