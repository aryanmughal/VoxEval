# VoxEval AI — Frontend API Client Architecture



## 1. Document information



| Property | Value |

|---|---|

| Project | VoxEval AI |

| Application version | 0.1.0 |

| Development phase | Practical 1.6C-A2 |

| Documentation date | 2026-12-10 |

| Implementation status | Functionally validated |

| Architecture | Typed, same-origin HTTP API communication |



## 2. Objective



Implement a reusable, strongly typed, runtime-validated communication layer between the Next.js frontend and FastAPI backend.



The API client establishes the communication foundation for persistent conversation management, conversational inference, real-time streaming, speech processing and scientific telemetry integration.



## 3. Technology stack



| Component | Technology |

|---|---|

| Frontend framework | Next.js 16.5.1 |

| Programming language | TypeScript 5.9.3 |

| Frontend runtime | Node.js 24.21.0 |

| Backend framework | FastAPI |

| Backend runtime | Python 3.11.9 |

| Inference engine | Ollama 0.40.21 |

| Default language model | qwen2.5:3b |

| Database | SQLite 3.45.1 |

| Communication protocol | HTTP/JSON |

| Browser testing | Playwright |

| Operating system | Windows |



## 4. Implementation structure



| File | Responsibility |

|---|---|

| frontend/src/types/api.ts | TypeScript API response contracts |

| frontend/src/lib/api/errors.ts | Structured API errors |

| frontend/src/lib/api/validators.ts | Runtime response validation |

| frontend/src/lib/api/client.ts | Centralized HTTP request execution |

| frontend/src/lib/api/system.ts | Typed application and system endpoints |

| frontend/scripts/verify-api-client.ts | Automated API client verification |

| frontend/scripts/verify-api-live.ts | Live backend communication verification |

| frontend/next.config.ts | Same-origin backend proxy configuration |

| frontend/package.json | Permanent validation commands |



## 5. Communication architecture



Communication flow:



Frontend → Typed endpoint functions → Centralized HTTP client → Next.js reverse proxy → FastAPI backend.



Returned responses undergo HTTP status processing, JSON parsing and runtime contract validation before being returned as typed frontend data.



Local service configuration:



\- Next.js frontend: http://127.0.0.1:3000

\- FastAPI backend: http://127.0.0.1:8000

\- Ollama inference engine: http://127.0.0.1:11434

\- Frontend proxy prefix: /backend-api



## 6. Supported API endpoints



| Backend endpoint | Frontend proxy endpoint |

|---|---|

| / | /backend-api |

| /health | /backend-api/health |

| /api/v1/system | /backend-api/api/v1/system |

| /api/v1/models | /backend-api/api/v1/models |



All four endpoints were verified through the development and production frontend environments.



## 7. Runtime response validation



API responses are treated as untrusted data before runtime validation.



Validation covers application metadata, backend health information, system information and installed language model metadata.



TypeScript interfaces provide compile-time contracts, while runtime validators protect the application against unexpected response structures.



Model listing validation includes consistency between the declared model count and the returned model collection.



## 8. Structured error handling



| Error code | Description |

|---|---|

| network\_error | Network or transport communication failure |

| timeout | Request exceeded its configured time budget |

| cancelled | Request cancelled by the caller |

| http\_error | Unsuccessful HTTP response |

| invalid\_json | Response contains invalid JSON |

| invalid\_response | Response violates its runtime contract |

| invalid\_request | Invalid request configuration |



The API client preserves HTTP status codes and available backend error details.



## 9. Request lifecycle management



The default request timeout is 10,000 milliseconds.



The client supports caller-controlled cancellation through AbortSignal and internal timeout cancellation through AbortController.



Timeout protection includes response-body consumption.



Automatic retries are not implemented, preventing unintended repetition of future state-changing requests.



Unexpected HTTP redirects are rejected.



## 10. Backend health semantics



HTTP 200 with a valid healthy response indicates successful backend and Ollama connectivity.



HTTP 503 with a valid degraded response indicates that the backend is reachable but Ollama connectivity is unavailable.



Invalid health payloads and inconsistent HTTP status combinations are rejected.



Backend health does not independently establish that every speech model or inference operation is ready.



## 11. Defect identification and resolution



### 11.1 Canonical proxy URL



The root proxy URL with a trailing slash produced HTTP 308 Permanent Redirect.



The canonical URL without the trailing slash returned HTTP 200.



The API client was corrected to construct /backend-api for the root endpoint while preserving all other endpoint paths.



The live verification script was updated to accept the canonical root path.



Automated verification group 29 protects against recurrence of this defect.



Unexpected redirect protection remains enabled.



### 11.2 Duplicate variable declaration



A duplicate requestPath declaration introduced during manual editing caused a TypeScript syntax failure.



The duplicate declaration was removed. Compilation, automated verification and live communication subsequently passed.



### 11.3 Browser regression server conflict



Playwright could not start its dedicated development server while another Next.js development server was running in the same project directory.



The existing frontend server was stopped before executing the complete validation pipeline.



All 22 browser tests subsequently passed.



### 11.4 PowerShell variable conflict



The initial production page verification used the reserved PowerShell variable HOME.



The verification procedure was corrected to use homeResponse and researchResponse.



Both production pages subsequently returned HTTP 200.



## 12. Scientific model metadata



| Parameter | Value |

|---|---|

| Model | qwen2.5:3b |

| Parameters | 3.1B |

| Model size | 1,929,912,432 bytes |

| Quantization | Q4\_K\_M |

| Supported context length | 32,768 tokens |

| Embedding dimension | 2,048 |

| Model format | GGUF |



The supported context length is model metadata and must not be interpreted as the active inference context configuration.



## 13. Final regression verification



| Verification | Passed | Failed |

|---|---:|---:|

| Scientific metrics | 11 | 0 |

| Scientific statistics | 10 | 0 |

| Scientific configuration | 17 | 0 |

| Scientific integration | 13 | 0 |

| API client verification | 29 | 0 |

| Playwright browser tests | 22 | 0 |

| Backend pytest | 426 | 0 |

| Combined automated verification | 528 | 0 |



The combined total includes individual tests and verification groups. It is not a measure of source code coverage.



Backend execution time: 14.92 seconds.



Backend warning count: 1.



Additional validation:



| Verification | Result |

|---|---|

| Python dependency compatibility | Passed |

| TypeScript compilation | Passed |

| ESLint | Passed |

| Fresh production build | Passed |

| Development live API verification | 4/4 passed |

| Production live API verification | 4/4 passed |

| Production home page | HTTP 200 |

| Production research page | HTTP 200 |

| Production proxy consistency | Passed |

| Canonical production root URL | HTTP 200 |



## 14. Database integrity



| Property | Result |

|---|---|

| Database exists | True |

| SQLite version | 3.45.1 |

| Integrity | ok |

| Foreign keys enabled | True |

| Journal mode | WAL |

| Conversations table | Present |

| Messages table | Present |



No database migration was required during this practical.



## 15. Permanent validation commands



| Command | Purpose |

|---|---|

| npm run test:scientific | Execute all scientific verification groups |

| npm run test:api | Execute automated API client verification |

| npm run test:api:live | Execute live backend API verification |

| npm run test:e2e | Execute browser integration tests |

| npm run typecheck | Verify TypeScript compilation |

| npm run lint | Verify coding standards |

| npm run build | Generate production frontend build |

| npm run validate | Execute complete automated frontend validation |

| python -m pytest -q | Execute backend regression tests |

| python -m pip check | Verify Python dependency compatibility |

| python -m scripts.verify\_database | Verify database integrity |



Live API verification is maintained separately because it requires running backend and frontend services.



## 16. Security considerations and limitations



The API client restricts request paths, validates response structures and rejects unexpected redirects.



The same-origin proxy simplifies local browser communication but is not an authentication or authorization boundary.



The current implementation is intended for local development.



Public deployment requires additional access control, endpoint exposure review, request limits, secure transport and operational monitoring.



The Node.js MODULE\_TYPELESS\_PACKAGE\_JSON warning remains a non-blocking development warning.



The frontend conversation interface still uses simulated conversation responses. Real conversational inference will be integrated in subsequent practicals.



## 17. Validation conclusion



The typed API client architecture has passed scientific verification, automated API verification, browser regression testing, backend regression testing and production communication verification.



The implementation is ready for live backend health monitoring.



## 18. Next development milestone



Practical 1.6C-A3 — Live Backend Health Monitoring and Dynamic Frontend Connection Status.



Planned capabilities:



\- Periodic backend health polling.

\- Healthy, degraded, offline and checking states.

\- Automatic connectivity recovery detection.

\- Request timeout and cancellation.

\- Prevention of overlapping polling requests.

\- React component lifecycle cleanup.

\- Dynamic frontend status bar integration.



## 19. Verification provenance



The results documented above are based on local terminal outputs and developer-confirmed acceptance checks performed on the VoxEval AI development environment.
