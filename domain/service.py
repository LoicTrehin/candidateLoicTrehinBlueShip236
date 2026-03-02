from pydantic import ValidationError
from domain.models import Event, TypeEnum, StatusEnum
from domain.payloads import (
    CompartmentRegisteredPayload, ReservationCreatedPayload, ParcelDepositedPayload,
    ParcelPickedUpPayload, ReservationExpiredPayload, FaultReportedPayload, FaultClearedPayload
)
from infrastructure.projection import StateProjection
from infrastructure.event_store import EventStore

class DomainRuleViolationError(Exception):
    pass

class LockStreamService:
    def __init__(self, store: EventStore, projection: StateProjection):
        self.store = store
        self.projection = projection

    def process_event(self, event: Event) -> bool:
        self._check_invariants(event)
        
        is_new = self.store.append(event)
        if not is_new:
            return False
            
        self.projection.apply_event(event)
        return True

    def _check_invariants(self, event: Event):
        
        if event.type == TypeEnum.CompartmentRegistered:
            payload = CompartmentRegisteredPayload(**event.payload)
            if payload.compartment_id in self.projection.compartments:
                raise DomainRuleViolationError(f"Compartment {payload.compartment_id} already exists.")

        elif event.type == TypeEnum.ReservationCreated:
            payload = ReservationCreatedPayload(**event.payload)
            
            if payload.compartment_id not in self.projection.compartments:
                raise DomainRuleViolationError(f"Compartment {payload.compartment_id} does not exist.")
                
            if self.projection.compartments[payload.compartment_id].active_reservation is not None:
                raise DomainRuleViolationError("This compartment is already reserved.")
                
            if self.projection.compartments[payload.compartment_id].degraded:
                raise DomainRuleViolationError("This compartment is degraded (severe fault) and inactive.")

        elif event.type == TypeEnum.ParcelDeposited:
            payload = ParcelDepositedPayload(**event.payload)
            
            if payload.reservation_id not in self.projection.reservations:
                raise DomainRuleViolationError("Unknown reservation.")
                
            status = self.projection.reservations[payload.reservation_id].status
            if status != StatusEnum.CREATED:
                raise DomainRuleViolationError(f"Deposit impossible, reservation status is {status}.")

        elif event.type == TypeEnum.ParcelPickedUp:
            payload = ParcelPickedUpPayload(**event.payload)
            
            if payload.reservation_id not in self.projection.reservations:
                raise DomainRuleViolationError("Unknown reservation.")
            
            if payload.compartment_id not in self.projection.compartments:
                raise DomainRuleViolationError(f"Compartment {payload.compartment_id} does not exist.")
             
            status = self.projection.reservations[payload.reservation_id].status
            if status != StatusEnum.DEPOSITED:
                raise DomainRuleViolationError(f"Pickup impossible, status is {status} (expected: DEPOSITED).")

        elif event.type == TypeEnum.ReservationExpired:
            payload = ReservationExpiredPayload(**event.payload)
            if payload.reservation_id not in self.projection.reservations:
                raise DomainRuleViolationError("Unknown reservation.")
            if payload.compartment_id not in self.projection.compartments:
                raise DomainRuleViolationError(f"Compartment {payload.compartment_id} does not exist.")
            
            status = self.projection.reservations[payload.reservation_id].status
            if status in [StatusEnum.EXPIRED, StatusEnum.PICKED_UP]:
                 raise DomainRuleViolationError("Reservation is already completed.")

        elif event.type == TypeEnum.FaultReported:
            payload = FaultReportedPayload(**event.payload)
            if payload.compartment_id not in self.projection.compartments:
                raise DomainRuleViolationError("This compartment does not exist.")

        elif event.type == TypeEnum.FaultCleared:
            payload = FaultClearedPayload(**event.payload)
            
            if payload.fault_event_id not in self.projection.active_faults:
                raise DomainRuleViolationError("Unknown or already cleared fault.")
                
            original_fault = self.projection.active_faults[payload.fault_event_id]
            if original_fault.compartment_id != payload.compartment_id:
                raise DomainRuleViolationError("Fault ID does not match this compartment.")