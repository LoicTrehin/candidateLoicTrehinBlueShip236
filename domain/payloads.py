from pydantic import BaseModel

class CompartmentRegisteredPayload(BaseModel):
    compartment_id: str

class ReservationCreatedPayload(BaseModel):
    reservation_id: str
    compartment_id: str

class ParcelDepositedPayload(BaseModel):
    reservation_id: str

class ParcelPickedUpPayload(BaseModel):
    reservation_id: str
    compartment_id: str

class ReservationExpiredPayload(BaseModel):
    reservation_id: str
    compartment_id: str

class FaultReportedPayload(BaseModel):
    compartment_id: str
    severity: int

class FaultClearedPayload(BaseModel):
    compartment_id: str
    fault_event_id: str