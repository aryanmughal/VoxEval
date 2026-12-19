

\# VoxEval AI - Frontend Health Monitoring Architecture



\## 1. Document information



| Property | Value |

|---|---|

| Project | VoxEval AI |

| Application version | 0.1.0 |

| Development phase | 1.6C-A3 and 1.6C-A4 |

| Documentation date | 2026-12-10 |

| Implementation status | Functionally validated |

| Testing status | Automated and live validation completed |

| Architecture | Client-side periodic backend health monitoring |



\## 2. Objective



Implement reliable frontend monitoring of FastAPI and Ollama

connectivity using the existing typed API communication layer.



The monitoring system must identify backend availability,

partial service degradation, communication failures and

automatic service recovery without requiring a browser refresh.



\## 3. Technology stack



| Component | Technology |

|---|---|

| Frontend | Next.js 16.5.1 |

| Frontend library | React 19.3.1 |

| Programming language | TypeScript 5.9.3 |

| Frontend runtime | Node.js 24.21.0 |

| Backend | FastAPI |

| Backend runtime | Python 3.11.9 |

| Inference engine | Ollama 0.40.21 |

| Default LLM | qwen2.5:3b |

| Database | SQLite 3.45.1 |

| Browser automation | Playwright |

| Browser engine | Chromium |

| Operating system | Windows |



\## 4. Implementation structure



| File | Responsibility |

|---|---|

| frontend/src/types/health.ts | Health monitoring contracts and defaults |

| frontend/src/hooks/useBackendHealth.ts | Polling, cancellation and state management |

| frontend/src/components/layout/StatusBar.tsx | Dynamic connectivity presentation |

| frontend/src/lib/api/system.ts | Typed backend health endpoint |

| frontend/src/lib/api/client.ts | HTTP execution and timeout management |

| frontend/tests/e2e/helpers/health.ts | Reusable health testing utilities |

| frontend/tests/e2e/health.spec.ts | Automated health monitoring tests |

| frontend/package.json | Permanent health testing commands |



\## 5. Communication architecture



The monitoring request follows this sequence:



StatusBar component

\-> useBackendHealth hook

\-> getBackendHealth endpoint function

\-> Centralized typed API client

\-> Next.js reverse proxy

\-> FastAPI health endpoint

\-> Ollama connectivity verification.



Validated responses are returned through the same communication

layer and converted into a frontend health monitoring snapshot.



\## 6. Service configuration



| Service | Address |

|---|---|

| Development frontend | http://127.0.0.1:3000 |

| Production frontend | http://127.0.0.1:3000 |

| Playwright testing server | http://127.0.0.1:3100 |

| FastAPI backend | http://127.0.0.1:8000 |

| Ollama | http://127.0.0.1:11434 |

| Frontend health endpoint | /backend-api/health |

| Backend health endpoint | /health |



Development and production frontend servers are operated

separately because they use the same local port.



\## 7. Monitoring configuration



| Parameter | Value |

|---|---|

| Initial health request | Immediately after component mounting |

| Polling delay | 15,000 milliseconds |

| Request timeout | 10,000 milliseconds |

| Scheduling mechanism | Recursive setTimeout |

| Concurrent requests | One per active monitoring lifecycle |

| Cancellation mechanism | AbortController |

| Recovery mechanism | Subsequent successful polling request |

| Timestamp format | ISO 8601 |

| Displayed timestamp | Local browser time |



The polling delay begins after the current request completes.



The actual interval between request start times includes the

request duration and the configured polling delay.



\## 8. Health monitoring states



| State | Condition | Presentation |

|---|---|---|

| Checking | Initial request pending | Blue |

| Healthy | Valid HTTP 200 healthy response | Green |

| Degraded | Valid HTTP 503 degraded response | Amber |

| Offline | No valid health response obtained | Red |



The offline state indicates unsuccessful health verification.



It does not independently prove that the backend process has

stopped because network failures, timeouts, proxy errors and

invalid responses can produce the same frontend state.



\## 9. Health monitoring snapshot



The monitoring snapshot contains:



\- status: Current connection classification.

\- response: Latest valid health response, or null.

\- lastCheckedAt: Latest completed health request timestamp.

\- lastSuccessfulAt: Latest valid backend response timestamp.

\- error: Normalized communication failure message.

\- consecutiveFailures: Consecutive failed request count.



A valid degraded response is considered successful communication

with the backend, even though Ollama is unavailable.



Therefore, degraded responses reset the communication failure

counter and update the last valid response timestamp.



\## 10. Polling lifecycle



The monitoring hook performs the following operations:



1\. Initialize the checking state.

2\. Execute an immediate backend health request.

3\. Validate HTTP status and response structure.

4\. Publish the corresponding connection state.

5\. Wait for the configured polling delay.

6\. Execute the next health request.

7\. Repeat while the monitoring component remains active.



During component cleanup, the monitoring hook clears the

scheduled timer, aborts the active request and prevents

obsolete asynchronous operations from updating React state.



Recursive scheduling prevents overlapping polling requests

within the same active monitoring lifecycle.



\## 11. Dynamic frontend status bar



The status bar displays:



\- Current backend connection status.

\- Current Ollama connection status.

\- Validated default model information.

\- Latest completed health check timestamp.

\- Application version.

\- Local research environment identification.



The connection indicator uses accessible status announcements

through role=status and aria-live=polite.



Responsive presentation hides secondary metadata on smaller

screens while retaining primary connectivity indicators.



\## 12. Error handling



The monitoring implementation uses the existing typed API

client and structured error handling architecture.



Handled conditions include:



\- Network transport failures.

\- Request timeouts.

\- Invalid JSON responses.

\- Invalid response structures.

\- Inconsistent HTTP and payload status.

\- Upstream proxy failures.

\- Component lifecycle cancellation.



A failed request removes the current validated response from

the monitoring snapshot to prevent stale connectivity claims.



The timestamp of the last valid response is preserved.



\## 13. Automated testing methodology



Playwright browser tests intercept the frontend health endpoint

and provide controlled HTTP responses or transport failures.



This approach exercises the actual frontend components,

monitoring hook, API client and runtime response validators.



Controlled asynchronous gates are used to simulate pending

requests and timeout conditions.



Mocked tests do not require repeated real service outages.



\## 14. Health monitoring test results



| ID | Test | Result |

|---|---|---|

| 01 | Initial checking state | PASS |

| 02 | Healthy backend response | PASS |

| 03 | Healthy metadata and timestamp | PASS |

| 04 | Valid degraded response | PASS |

| 05 | Invalid JSON response | PASS |

| 06 | Invalid response structure | PASS |

| 07 | Inconsistent HTTP and payload status | PASS |

| 08 | Network transport failure | PASS |

| 09 | Upstream proxy failure | PASS |

| 10 | Request timeout | PASS |

| 11 | Automatic offline recovery | PASS |

| 12 | Automatic degraded recovery | PASS |

| 13 | Periodic polling behavior | PASS |

| 14 | Pending request cancellation during navigation | PASS |

| 15 | Workspace navigation | PASS |

| 16 | Mobile status bar responsiveness | PASS |



Total new health monitoring tests: 16.



All 16 tests passed according to local validation confirmation.



\## 15. Real FastAPI outage experiment



The frontend was initially connected to a healthy backend.



FastAPI was temporarily stopped while the frontend and Ollama

remained operational.



Observed results:



\- Frontend detected unavailable backend connectivity.

\- Backend status changed to the offline state.

\- The frontend remained operational.

\- Health monitoring continued.

\- FastAPI was restarted.

\- Healthy connectivity was restored automatically.

\- No browser refresh was required.



Result: PASS.



\## 16. Real Ollama degraded-state experiment



The frontend was initially connected to FastAPI and Ollama.



Ollama was temporarily stopped while FastAPI and the production

frontend remained operational.



Observed results:



\- FastAPI remained reachable.

\- The health endpoint returned a degraded HTTP 503 response.

\- The production frontend displayed Backend degraded.

\- Ollama was restarted.

\- The backend returned to the healthy state.

\- The frontend automatically detected restored connectivity.

\- No browser refresh was required.



Result: PASS.



\## 17. Consolidated regression verification



| Verification | Passed | Failed |

|---|---:|---:|

| Scientific metrics verification | 11 | 0 |

| Scientific statistics verification | 10 | 0 |

| Scientific configuration verification | 17 | 0 |

| Scientific integration verification | 13 | 0 |

| API client verification | 29 | 0 |

| Existing browser integration tests | 22 | 0 |

| New health monitoring browser tests | 16 | 0 |

| Backend pytest | 426 | 0 |

| Combined automated verification | 544 | 0 |



The combined total includes individual tests and verification

groups. It is not a measurement of source code coverage.



\## 18. Additional validation



| Verification | Result |

|---|---|

| TypeScript compilation | PASS |

| ESLint | PASS |

| Fresh production build | PASS |

| Production live API verification | 4/4 PASS |

| Python dependency compatibility | PASS |

| SQLite database integrity | PASS |

| Real FastAPI outage and recovery | PASS |

| Real Ollama degradation and recovery | PASS |

| Git tracked whitespace verification | PASS |



\## 19. Permanent validation commands



| Command | Purpose |

|---|---|

| npm run test:health | Execute dedicated health monitoring tests |

| npm run test:health:headed | Execute health tests in a visible browser |

| npm run test:e2e | Execute all browser integration tests |

| npm run test:e2e:report | Inspect the Playwright HTML report |

| npm run test:scientific | Execute scientific verification |

| npm run test:api | Execute typed API client verification |

| npm run test:api:live | Execute real backend API verification |

| npm run typecheck | Verify TypeScript compilation |

| npm run lint | Verify frontend coding standards |

| npm run build | Generate the production frontend |

| npm run validate | Execute complete frontend regression validation |

| python -m pytest -q | Execute backend regression tests |

| python -m pip check | Verify Python dependency compatibility |

| python -m scripts.verify\_database | Verify SQLite database integrity |



\## 20. Scientific and engineering limitations



The real service outage experiments establish functional

failure detection and recovery under the tested conditions.



They do not establish statistically reliable recovery latency,

service availability percentages or production reliability.



Precise outage detection and recovery durations were not

recorded in the supplied acceptance results.



Browser background-tab throttling can delay health polling.



The configured polling interval is not a hard real-time

monitoring guarantee.



The navigation cancellation test verifies browser request

cancellation but does not independently establish that React

component cleanup caused the cancellation.



The polling test verifies request scheduling behavior but

does not exhaustively test every possible concurrency condition.



The health endpoint verifies backend and Ollama connectivity.

It does not independently establish ASR, TTS or model inference

readiness.



The current monitoring state is maintained in frontend memory

and is not persisted as a historical telemetry dataset.



The application remains intended for local development.

Production deployment requires additional authentication,

authorization, monitoring and operational security controls.



\## 21. Database and dependency impact



No database migration was required.



No additional Python or JavaScript dependencies were required.



The implementation reuses the existing typed API client,

React frontend, FastAPI health endpoint and Playwright

testing infrastructure.



\## 22. Validation conclusion



The frontend health monitoring architecture has passed

automated browser integration testing, complete regression

validation, production verification and real service

failure-recovery experiments.



Phase 1.6C-A is functionally validated and ready for the

persistent conversation management milestone.



\## 23. Next development milestone



Practical 1.6C-B - Persistent Conversation Management.



Planned capabilities:



\- Typed conversation API contracts.

\- Runtime conversation response validation.

\- Persistent conversation creation.

\- Backend conversation listing.

\- Conversation history retrieval.

\- Conversation renaming.

\- Conversation deletion.

\- Frontend state synchronization.

\- Persistence across browser refreshes.

\- Automated CRUD integration testing.



\## 24. Verification provenance



The results documented here are based on local execution

and developer-confirmed acceptance checks.



No unmeasured latency values, reliability percentages or

experiment durations have been introduced.



