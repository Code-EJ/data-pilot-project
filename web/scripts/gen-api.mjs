import { execFileSync } from "node:child_process";

// OpenAPI is exported by the FastAPI process, never inferred from handwritten interfaces.
// A local JSON file is useful when validating a backend branch before integration.
const source = process.argv[2] || "http://localhost:8000/openapi.json";
execFileSync("openapi-typescript", [source, "--output", "lib/api/schema.generated.ts"], { stdio: "inherit" });
