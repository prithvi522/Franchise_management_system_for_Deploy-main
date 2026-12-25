const { spawn, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const backendPath = path.resolve(__dirname, "..", "backend");
const venvPath = path.join(backendPath, "venv");
const pythonPath = process.platform === "win32"
  ? path.join(venvPath, "Scripts", "python.exe")
  : path.join(venvPath, "bin", "python");

function run(command, args) {
  const result = spawnSync(command, args, { cwd: backendPath, stdio: "inherit" });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}

try {
  if (!fs.existsSync(pythonPath)) {
    const systemPython = process.platform === "win32" ? "python" : "python3";
    console.log("Creating the backend virtual environment...");
    run(systemPython, ["-m", "venv", venvPath]);
    console.log("Installing backend dependencies...");
    run(pythonPath, ["-m", "pip", "install", "-r", path.join(backendPath, "requirements.txt")]);
  }

  console.log("Applying database migrations...");
  run(pythonPath, ["manage.py", "migrate", "--noinput"]);

  console.log("Starting Django on http://127.0.0.1:8000...");
  const server = spawn(pythonPath, ["manage.py", "runserver", "0.0.0.0:8000"], {
    cwd: backendPath,
    stdio: "inherit",
  });
  server.on("error", (error) => {
    console.error("Could not start the backend:", error.message);
    process.exit(1);
  });
  server.on("exit", (code) => process.exit(code ?? 0));
} catch (error) {
  console.error("Backend failed to start:", error.message);
  process.exit(1);
}
