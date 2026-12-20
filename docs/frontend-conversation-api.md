# VoxEval AI — Persistent Conversation API Architecture

## 1. Implementation identification

- Project: VoxEval AI
- Phase: 1.6C-B
- Practical 1.6C-B1: Typed Persistent Conversation API Contracts and Runtime Validation
- Practical 1.6C-B2: Conversation API Client and CRUD Operations
- Documentation date: 10 December 2026

## 2. Objective

Implement a strongly typed, runtime-validated frontend communication layer for persistent conversation management using Next.js, TypeScript, FastAPI and SQLite.

## 3. Architecture

Frontend application → Conversation API client → Request normalization and runtime validation → Centralized HTTP client → Next.js reverse proxy → FastAPI → Conversation repository → SQLite.

## 4. Implemented files

| File | Responsibility |
|---|---|
| src/types/conversation-api.ts | Persistent conversation contracts |
| src/lib/api/conversation-input.ts | Request validation and normalization |
| src/lib/api/conversation-validators.ts | Runtime response validation |
| src/lib/api/client.ts | Centralized HTTP communication |
| src/lib/api/conversations.ts | Persistent CRUD operations |
| scripts/verify-conversation-contracts.ts | Contract verification |
| scripts/verify-conversation-api.ts | Mocked API verification |
| scripts/verify-conversation-api-live.ts | Live CRUD experiments |

All paths above are relative to the frontend directory.

## 5. Supported API operations

| Operation | HTTP method | Expected success status |
|---|---|---|
| Create conversation | POST | 201 |
| List conversations | GET | 200 |
| Retrieve conversation | GET | 200 |
| Rename conversation | PATCH | 200 |
| Delete conversation | DELETE | 204 |
| Retrieve messages | GET | 200 |

## 6. Request validation

The implementation validates conversation identifiers, titles, model names, system instructions, pagination parameters and supported request fields before transmitting requests.

Invalid inputs are rejected using structured API errors.

## 7. Runtime response validation

The implementation validates conversation metadata, timezone-aware timestamps, message roles, nullable scientific measurements, message ownership, duplicate identifiers, response counts and pagination consistency.

Missing scientific measurements remain null rather than being incorrectly converted into zero.

## 8. HTTP 204 implementation

The centralized HTTP client supports successful responses without JSON content through requestNoContent().

The implementation requires HTTP 204 and an empty response body. Existing JSON validation, timeout handling, cancellation and structured HTTP error processing are preserved.

During implementation, a missing HTTP 204 processing block was identified in client.ts. The block was inserted after reading rawBody and checking cancellation, but before JSON parsing.

Subsequent verification confirmed successful deletion handling and backward compatibility.

## 9. Error handling

Supported error classifications include:

- invalid_request
- invalid_response
- invalid_json
- http_error
- network_error
- timeout
- cancelled

Response identifiers and pagination metadata are checked against the original request.

## 10. Live CRUD experiment

Experiment ID: 151e842e-b606-42e3-ba5e-561ff5216c57

Temporary conversation ID: cca06fc7-3809-42a9-8395-1b4a37528ce4

| Measurement | Observed result |
|---|---|
| Successful checks | 10/10 |
| Failed checks | 0 |
| Observed runtime | 0.2238 seconds |
| Temporary conversation deletion | Verified |
| Deleted conversation HTTP 404 | Verified |
| Deleted message endpoint HTTP 404 | Verified |
| Absence from listing | Verified |

The experiment did not require LLM inference, speech recognition or speech synthesis.

## 11. Automated verification

Following the HTTP 204 correction, the following results were directly confirmed through terminal output:

| Verification | Result |
|---|---|
| Centralized API client | 29/29 passed |
| Conversation contracts | 30/30 passed |
| Conversation API operations | 30/30 passed |
| TypeScript compilation | Passed |
| ESLint | Passed |
| Live CRUD verification | 10/10 passed |

## 12. Consolidated regression inventory

The previously reported successful regression inventory consists of:

| Category | Count |
|---|---:|
| Backend pytest tests | 426 |
| Scientific verification groups | 51 |
| Centralized API client groups | 29 |
| Conversation contract groups | 30 |
| Conversation API groups | 30 |
| Playwright browser tests | 38 |
| Total | 604 |

The final consolidated regression after the HTTP 204 correction must be confirmed before the Git checkpoint.

## 13. Database protection

Live verification uses uniquely identified temporary conversations.

Cleanup is restricted to the temporary conversation identifier returned by the backend. Existing research conversations are not deliberately modified.

If a creation response is lost after the backend commits the record, automatic cleanup may require manual identification using the unique experiment title.

## 14. Research limitations

- The observed runtime represents one experiment and is not a statistically validated performance benchmark.
- Persistence across backend restarts requires additional verification.
- Concurrent mutation reliability requires additional testing.
- Deletion cascade behavior for nonempty conversations is not established by this experiment.
- Authentication and authorization are outside the current implementation scope.
- The frontend conversation interface still uses simulated state.

## 15. Dependency management

No additional npm or Python dependencies were introduced.

No database schema migrations were required.

The Node.js MODULE_TYPELESS_PACKAGE_JSON warning remains non-blocking.

## 16. Upcoming development

Practical 1.6C-B3 will implement the persistent conversation state management hook, including loading, selection, pagination, cancellation, error handling and stale response protection.

Subsequent practicals will integrate the persistent state with the sidebar and conversation interface.
