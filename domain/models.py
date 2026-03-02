from enum import Enum
from pydantic import BaseModel
from datetime import datetime
from typing import Any
from uuid import UUID

class StatusEnum(str, Enum):
    CREATED = "CREATED"
    DEPOSITED = "DEPOSITED"
    PICKED_UP = "PICKED_UP"
    EXPIRED = "EXPIRED"

class ReservationStatus(BaseModel):
    reservation_id: str
    status: StatusEnum

class CompartmentStatus(BaseModel):
    compartment_id: str
    degraded: bool
    active_reservation: str | None

class LockerSummary(BaseModel):
    locker_id: str
    compartments: int
    active_reservations: int
    degraded_compartments: int
    state_hash: str

class TypeEnum(str, Enum):
    CompartmentRegistered = "CompartmentRegistered"
    ReservationCreated = "ReservationCreated"
    ParcelDeposited = "ParcelDeposited"
    ParcelPickedUp = "ParcelPickedUp"
    ReservationExpired = "ReservationExpired"
    FaultReported = "FaultReported"
    FaultCleared = "FaultCleared"

class Event(BaseModel):
    event_id: UUID
    occurred_at: datetime
    locker_id: str
    type: TypeEnum
    payload: dict[str, Any]
