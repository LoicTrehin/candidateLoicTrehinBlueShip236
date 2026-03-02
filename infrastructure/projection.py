import hashlib
from domain.models import Event, TypeEnum, LockerSummary, CompartmentStatus, ReservationStatus, StatusEnum
from domain.payloads import CompartmentRegisteredPayload, ReservationCreatedPayload, ParcelDepositedPayload, ParcelPickedUpPayload, ReservationExpiredPayload, FaultReportedPayload, FaultClearedPayload

class StateProjection:
    def __init__(self):
        self.reservations: dict[str, ReservationStatus] = {}
        self.compartments: dict[str, CompartmentStatus] = {}
        self.lockers: dict[str, LockerSummary] = {}
        self.active_faults: dict[str, FaultReportedPayload] = {}

    def rebuild(self, events: list[Event]):
        self.reservations.clear()
        self.compartments.clear()
        self.lockers.clear()
        self.active_faults.clear()
        
        for event in events:
            self.apply_event(event)

    def apply_event(self, event: Event):
        if event.type == TypeEnum.CompartmentRegistered:
            self._handle_compartment_registered(event)
        elif event.type == TypeEnum.ReservationCreated:
            self._handle_reservation_created(event)
        elif event.type == TypeEnum.ParcelDeposited:
            self._handle_parcel_deposited(event)
        elif event.type == TypeEnum.ParcelPickedUp:
            self._handle_parcel_picked_up(event)
        elif event.type == TypeEnum.ReservationExpired:
            self._handle_reservation_expired(event)
        elif event.type == TypeEnum.FaultReported:
            self._handle_fault_reported(event)
        elif event.type == TypeEnum.FaultCleared:
            self._handle_fault_cleared(event)
            
        self._update_state_hash(event.locker_id, str(event.event_id))

    def _handle_compartment_registered(self, event: Event):
        payload = CompartmentRegisteredPayload(**event.payload)
        locker_id = event.locker_id
        
        self.compartments[payload.compartment_id] = CompartmentStatus(
            compartment_id=payload.compartment_id,
            degraded=False,
            active_reservation=None
        )
        
        if locker_id in self.lockers:
            self.lockers[locker_id].compartments += 1
        else:
            self.lockers[locker_id] = LockerSummary(
                locker_id=locker_id,
                compartments=1,
                active_reservations=0,
                degraded_compartments=0,
                state_hash=""
            )

    def _handle_reservation_created(self, event: Event):
        payload = ReservationCreatedPayload(**event.payload)
        
        self.reservations[payload.reservation_id] = ReservationStatus(
            reservation_id=payload.reservation_id,
            status=StatusEnum.CREATED
        )
        self.lockers[event.locker_id].active_reservations += 1
        self.compartments[payload.compartment_id].active_reservation = payload.reservation_id

    def _handle_parcel_deposited(self, event: Event):
        payload = ParcelDepositedPayload(**event.payload)
        self.reservations[payload.reservation_id].status = StatusEnum.DEPOSITED

    def _handle_parcel_picked_up(self, event: Event):
        payload = ParcelPickedUpPayload(**event.payload)
        
        self.reservations[payload.reservation_id].status = StatusEnum.PICKED_UP
        self.compartments[payload.compartment_id].active_reservation = None
        self.lockers[event.locker_id].active_reservations -= 1

    def _handle_reservation_expired(self, event: Event):
        payload = ReservationExpiredPayload(**event.payload)
        
        self.reservations[payload.reservation_id].status = StatusEnum.EXPIRED
        self.compartments[payload.compartment_id].active_reservation = None
        self.lockers[event.locker_id].active_reservations -= 1
    
    def _handle_fault_reported(self, event: Event):
        payload = FaultReportedPayload(**event.payload)
        
        self.active_faults[str(event.event_id)] = payload
        
        if payload.severity >= 3:
            if not self.compartments[payload.compartment_id].degraded:
                self.lockers[event.locker_id].degraded_compartments += 1
            self.compartments[payload.compartment_id].degraded = True
    
    def _handle_fault_cleared(self, event: Event):
        payload = FaultClearedPayload(**event.payload)
        
        if payload.fault_event_id in self.active_faults:
            del self.active_faults[payload.fault_event_id]
            
        if self.compartments[payload.compartment_id].degraded:
            self.compartments[payload.compartment_id].degraded = False
            self.lockers[event.locker_id].degraded_compartments -= 1

    def _update_state_hash(self, locker_id: str, event_id: str):
        current_hash = self.lockers[locker_id].state_hash
        combined = f"{current_hash}{event_id}"
        self.lockers[locker_id].state_hash = hashlib.sha256(combined.encode()).hexdigest()