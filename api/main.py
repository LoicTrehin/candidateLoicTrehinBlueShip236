from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from pydantic import ValidationError
from domain.models import Event, LockerSummary, CompartmentStatus, ReservationStatus
from domain.service import LockStreamService, DomainRuleViolationError
from infrastructure.event_store import EventStore
from infrastructure.projection import StateProjection

event_store = EventStore("events.jsonl")
projection = StateProjection()
service = LockStreamService(event_store, projection)

@asynccontextmanager
async def lifespan(app: FastAPI):
    events = event_store.load_all()
    projection.rebuild(events)
    yield

app = FastAPI(title="LockStream API", version="1.0.0", lifespan=lifespan)


@app.post("/events", status_code=status.HTTP_202_ACCEPTED)
async def ingest_event(event: Event):
    
    try:
        is_new = service.process_event(event)
        
        if is_new:
            return {"status": "accepted", "event_id": str(event.event_id)}
        else:
            return {"status": "duplicate", "event_id": str(event.event_id)}
            
    except DomainRuleViolationError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=e.errors()
        )


@app.get("/lockers/{locker_id}", response_model=LockerSummary)
async def get_locker_summary(locker_id: str):
    if locker_id not in projection.lockers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Locker {locker_id} not found"
        )
    return projection.lockers[locker_id]


@app.get("/lockers/{locker_id}/compartments/{compartment_id}", response_model=CompartmentStatus)
async def get_compartment_status(locker_id: str, compartment_id: str):
    if compartment_id not in projection.compartments:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Compartment {compartment_id} not found"
        )
    return projection.compartments[compartment_id]


@app.get("/reservations/{reservation_id}", response_model=ReservationStatus)
async def get_reservation_status(reservation_id: str):
    if reservation_id not in projection.reservations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reservation {reservation_id} not found"
        )
    return projection.reservations[reservation_id]
