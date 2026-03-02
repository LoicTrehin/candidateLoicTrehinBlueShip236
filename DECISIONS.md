# Architectural Decisions

## Context
I completed this project in about **5 hours**. I did not have prior experience with Event Sourcing, Python API or CQRS, but I learned a lot. I focused on building a clean and solid architecture.

## Key Decisions

### 1. The `payloads.py` file
The OpenAPI file says the event payload is completely open (`additionalProperties: true`). However, my code needs exact fields to check the domain rules. 
*Decision:* I created `payloads.py` with Pydantic models. My service uses these models to validate the data internally, without breaking the original API contract.

### 2. Remembering Active Faults
To clear a fault, the rules say we must check the original `FaultReported` event.
*Decision:* I created a hidden dictionary (`self.active_faults`) inside the `StateProjection`. It saves the active faults so the Service can easily verify them later.

### 3. State Hash
I used a cumulative `SHA-256` hash. Every time an event changes a locker, the code combines the old hash with the new `event_id` to generate the new state hash.

## Trade-offs (Due to the deadline)

Because of the strict 5-hour time limit, I had to make some compromises:

1. **No Automated Tests:** I spent my time building the domain logic and the architecture. I did not have enough time left to write the `pytest` suite.
2. **Reading the file for duplicates:** Right now, the `EventStore` reads the `events.jsonl` file to check if an event is a duplicate. This works well here, but for a real big application, it would be too slow. I would use an in-memory `Set` instead to be faster.