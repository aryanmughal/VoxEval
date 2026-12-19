
import assert from "node:assert/strict"; // Import assertion utilities

import {
  getApplication,
  getBackendHealth,
  getSystem,
  getModels,
} from "../src/lib/api/system.ts"; // Import the real typed endpoint functions

const FRONTEND_ORIGIN =
  "http://127.0.0.1:3000"; // Define the running Next.js frontend origin

const liveFetcher: typeof fetch = async (
  input,
  init,
) => {

  if (
    typeof input !== "string" || // Require a string-based API request path
    (
      input !== "/backend-api" && // Permit the canonical backend root URL
      !input.startsWith("/backend-api/") // Permit other backend proxy endpoints
    )
  ) {
    throw new Error("Unexpected API request path."); // Reject unexpected live test destinations
  }

  const url = new URL(
    input,
    FRONTEND_ORIGIN,
  ); // Resolve browser-relative paths for the Node.js runtime

  return fetch(
    url,
    init,
  ); // Execute the real request through the Next.js proxy
};

async function main(): Promise<void> {
  console.log(
    "\nVOXEVAL AI - LIVE API CLIENT VERIFICATION\n",
  ); // Display the live verification heading

  const options = {
    fetcher: liveFetcher,
    timeoutMs: 15_000,
  }; // Configure live proxy requests

  const application =
    await getApplication(options); // Retrieve validated application information

  assert.equal(
    application.application,
    "VoxEval AI",
  ); // Verify the expected backend application identity

  console.log(
    "[PASS] Application:",
    application.application,
    application.version,
  ); // Display the verified application information

  const health =
    await getBackendHealth(options); // Retrieve validated live health information

  assert.equal(
    health.status,
    "healthy",
  ); // Require healthy backend availability for this smoke test

  assert.equal(
    health.ollama,
    "connected",
  ); // Verify live Ollama connectivity

  console.log(
    "[PASS] Backend health:",
    health.status,
    health.ollama,
  ); // Display the verified backend health state

  const system =
    await getSystem(options); // Retrieve validated live system information

  assert.equal(
    system.application,
    application.application,
  ); // Verify consistent application identity

  console.log(
    "[PASS] System:",
    system.operating_system,
    system.python_version,
  ); // Display the verified backend runtime information

  const models =
    await getModels(options); // Retrieve validated live model metadata

  const defaultModel = models.models.find(
    (model) => model.name === health.default_model,
  ); // Locate the configured default language model

  assert.ok(
    defaultModel,
  ); // Verify that the configured model is installed

  console.log(
    "[PASS] Installed model:",
    defaultModel.name,
  ); // Display the verified model identifier

  console.table({
    model: defaultModel.name,
    size_bytes: defaultModel.size,
    parameter_size: defaultModel.details.parameter_size,
    quantization: defaultModel.details.quantization_level,
    supported_context_length: defaultModel.details.context_length,
    embedding_length: defaultModel.details.embedding_length,
  }); // Display live scientific model metadata

  console.log(
    "\n4 LIVE API ENDPOINT CHECKS PASSED",
  ); // Display the successful endpoint verification count

  console.log(
    "ALL LIVE API CLIENT CHECKS PASSED\n",
  ); // Confirm successful real backend communication
}

main().catch((error: unknown) => {
  console.error(
    "\nLIVE API VERIFICATION FAILED:",
    error,
  ); // Display the actual live verification failure

  process.exitCode = 1; // Return an unsuccessful process exit status
});
