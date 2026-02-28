"""Agent definitions for the hospital contact prototype."""

from mesa import Agent


class BasePersonAgent(Agent):
    """Common fields for all person-like agents."""

    def __init__(self, unique_id: str, model, role: str):
        super().__init__(unique_id=unique_id, model=model)
        self.role = role


class PatientAgent(BasePersonAgent):
    """Patient agent with room assignment."""

    def __init__(self, unique_id: str, model, room_id: str):
        super().__init__(unique_id=unique_id, model=model, role="patient")
        self.room_id = room_id


class NurseAgent(BasePersonAgent):
    """Nurse agent. Room caseload can be set by the model."""

    def __init__(self, unique_id: str, model):
        super().__init__(unique_id=unique_id, model=model, role="nurse")
        self.assigned_rooms: list[str] = []


class DoctorAgent(BasePersonAgent):
    """Doctor agent. Patient caseload can be set by the model."""

    def __init__(self, unique_id: str, model):
        super().__init__(unique_id=unique_id, model=model, role="doctor")
        self.assigned_patients: list[str] = []
