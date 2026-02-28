"""Mesa model for 1-day infection-free hospital contact generation."""

from __future__ import annotations

import random
from datetime import datetime

from mesa import Model

from src.agents import DoctorAgent, NurseAgent, PatientAgent
from src.schedule_blocks import (
    emit_ad_hoc_events,
    emit_doctor_round_events,
    emit_feeding_events,
    emit_nurse_round_events,
    emit_nurse_station_events,
    emit_roommate_events,
)
from src.utils_time import tick_to_hhmm, tick_to_minutes


class HospitalContactModel(Model):
    """Contact-event-only ABM prototype without infection dynamics."""

    def __init__(
        self,
        seed: int = 42,
        run_id: int | None = None,
        n_patients: int = 50,
        n_nurses: int = 10,
        n_doctors: int = 5,
        dt_min: int = 5,
        feeding_coverage_min: float = 0.6,
        feeding_coverage_max: float = 0.8,
        p_ad_hoc_tick: float = 0.25,
        ad_hoc_max_events_per_tick: int = 3,
        p_roommate_event_per_room_per_hour: float = 0.08,
        p_random_station_tick: float = 0.02,
    ):
        super().__init__(seed=seed)
        self.seed = seed
        self.rng = random.Random(seed)

        self.run_id = run_id if run_id is not None else int(datetime.now().strftime("%Y%m%d%H%M%S"))
        self.n_patients = n_patients
        self.n_nurses = n_nurses
        self.n_doctors = n_doctors
        self.n_rooms = 13

        self.dt_min = dt_min
        self.ticks_per_day = (24 * 60) // dt_min

        self.feeding_coverage_min = feeding_coverage_min
        self.feeding_coverage_max = feeding_coverage_max
        self.p_ad_hoc_tick = p_ad_hoc_tick
        self.ad_hoc_max_events_per_tick = ad_hoc_max_events_per_tick
        self.p_roommate_event_per_room_per_hour = p_roommate_event_per_room_per_hour
        self.p_random_station_tick = p_random_station_tick

        self.events: list[dict] = []
        self._doctor_round_dedup: set[tuple] = set()
        self._tick_pair_dedup: set[tuple] = set()

        self.room_capacity_map = self._build_room_capacity_map()
        self.room_occupants = {room_id: [] for room_id in self.room_capacity_map}

        self.patients: list[PatientAgent] = []
        self.nurses: list[NurseAgent] = []
        self.doctors: list[DoctorAgent] = []
        self.agent_index = {}

        self.patient_ids = [f"patient_{i}" for i in range(self.n_patients)]
        self.nurse_ids = [f"nurse_{i}" for i in range(self.n_nurses)]
        self.doctor_ids = [f"doctor_{i}" for i in range(self.n_doctors)]

        self._create_agents_and_assign_rooms()
        self._assign_doctor_caseloads()
        self._assign_nurse_room_caseloads()
        self.active_feeders = self.rng.sample(self.nurses, 2)

    def _build_room_capacity_map(self) -> dict[str, int]:
        """Fixed room capacities: 2x2-bed, 10x4-bed, 1x6-bed."""
        capacities = {}
        for i in range(2):
            capacities[f"room_{i}"] = 2
        for i in range(2, 12):
            capacities[f"room_{i}"] = 4
        capacities["room_12"] = 6
        return capacities

    def _create_agents_and_assign_rooms(self) -> None:
        """Create all agents and fill every bed deterministically (100% occupancy)."""
        patient_counter = 0
        for room_id, cap in self.room_capacity_map.items():
            for _ in range(cap):
                patient_id = f"patient_{patient_counter}"
                patient = PatientAgent(unique_id=patient_id, model=self, room_id=room_id)
                self.patients.append(patient)
                self.agent_index[patient_id] = patient
                self.room_occupants[room_id].append(patient_id)
                patient_counter += 1

        if patient_counter != self.n_patients:
            raise ValueError(
                f"Patient-room assignment mismatch: assigned={patient_counter}, expected={self.n_patients}"
            )

        for nurse_id in self.nurse_ids:
            nurse = NurseAgent(unique_id=nurse_id, model=self)
            self.nurses.append(nurse)
            self.agent_index[nurse_id] = nurse

        for doctor_id in self.doctor_ids:
            doctor = DoctorAgent(unique_id=doctor_id, model=self)
            self.doctors.append(doctor)
            self.agent_index[doctor_id] = doctor

    def _assign_doctor_caseloads(self) -> None:
        """Even patient split among doctors (deterministic)."""
        for idx, patient_id in enumerate(self.patient_ids):
            doctor = self.doctors[idx % self.n_doctors]
            doctor.assigned_patients.append(patient_id)

    def _assign_nurse_room_caseloads(self) -> None:
        """Distribute 13 rooms among 10 nurses (1-2 rooms per nurse)."""
        room_ids = list(self.room_capacity_map.keys())
        for idx, room_id in enumerate(room_ids):
            nurse = self.nurses[idx % self.n_nurses]
            nurse.assigned_rooms.append(room_id)

    def log_event(self, tick: int, actor, target, room_id: str, event_type: str, duration_min: int = 5) -> None:
        """Record a single contact event."""
        time_min = tick_to_minutes(tick, self.dt_min)
        self.events.append(
            {
                "run_id": self.run_id,
                "tick": tick,
                "time_min": time_min,
                "time_str": tick_to_hhmm(tick, self.dt_min),
                "actor_id": actor.unique_id,
                "actor_type": actor.role,
                "target_id": target.unique_id,
                "target_type": target.role,
                "room_id": room_id,
                "event_type": event_type,
                "duration_min": duration_min,
            }
        )

    def step(self, tick: int) -> None:
        """Execute one tick with all event blocks."""
        emit_nurse_round_events(self, tick)
        emit_doctor_round_events(self, tick)
        emit_feeding_events(self, tick)
        emit_ad_hoc_events(self, tick)
        emit_roommate_events(self, tick)
        emit_nurse_station_events(self, tick)

    def run_day(self) -> list[dict]:
        """Run exactly one 24-hour day and return event list."""
        for tick in range(self.ticks_per_day):
            self._tick_pair_dedup = set()
            self.step(tick)
        return self.events
