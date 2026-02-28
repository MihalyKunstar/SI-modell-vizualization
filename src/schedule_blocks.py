"""Schedule blocks and event generation helpers."""

from __future__ import annotations

import random
from typing import Iterable

from src.utils_time import is_tick_in_window


DOCTOR_WINDOWS = [("07:00", "08:00"), ("15:00", "16:00")]
NURSE_ROUND_WINDOWS = [("06:00", "07:00"), ("16:00", "17:00")]
FEEDING_WINDOWS = [("08:00", "09:00"), ("12:00", "13:00"), ("18:00", "19:00")]
AD_HOC_WINDOW = ("09:00", "15:00")
HANDOVER_WINDOWS = [("06:55", "07:05"), ("15:55", "16:05")]


def in_any_window(tick: int, dt_min: int, windows: Iterable[tuple[str, str]]) -> bool:
    """Return True if tick falls into at least one time window."""
    return any(is_tick_in_window(tick, dt_min, s, e) for s, e in windows)


def get_doctor_window_label(tick: int, dt_min: int) -> str | None:
    """Provide a stable label for doctor block to avoid duplicates inside a block."""
    for start, end in DOCTOR_WINDOWS:
        if is_tick_in_window(tick, dt_min, start, end):
            return f"{start}-{end}"
    return None


def emit_doctor_round_events(model, tick: int) -> None:
    """Generate one doctor->patient event per assigned patient in each doctor block."""
    window_label = get_doctor_window_label(tick, model.dt_min)
    if not window_label:
        return

    for doctor in model.doctors:
        for patient_id in doctor.assigned_patients:
            dedup_key = (window_label, doctor.unique_id, patient_id)
            if dedup_key in model._doctor_round_dedup:
                continue
            model._doctor_round_dedup.add(dedup_key)
            patient = model.agent_index[patient_id]
            model.log_event(
                tick=tick,
                actor=doctor,
                target=patient,
                room_id=patient.room_id,
                event_type="doctor_round",
            )


def emit_nurse_round_events(model, tick: int) -> None:
    """Generate nurse rounds based on deterministic room caseload."""
    if not in_any_window(tick, model.dt_min, NURSE_ROUND_WINDOWS):
        return

    for nurse in model.nurses:
        for room_id in nurse.assigned_rooms:
            for patient_id in model.room_occupants[room_id]:
                dedup_key = (tick, nurse.unique_id, patient_id, "nurse_round")
                if dedup_key in model._tick_pair_dedup:
                    continue
                patient = model.agent_index[patient_id]
                model._tick_pair_dedup.add(dedup_key)
                model.log_event(
                    tick=tick,
                    actor=nurse,
                    target=patient,
                    room_id=room_id,
                    event_type="nurse_round",
                )


def emit_feeding_events(model, tick: int) -> None:
    """Generate feeding events from 2 active feeder nurses per feeding block."""
    if not in_any_window(tick, model.dt_min, FEEDING_WINDOWS):
        return

    patients = model.patient_ids.copy()
    model.rng.shuffle(patients)
    coverage = model.rng.uniform(model.feeding_coverage_min, model.feeding_coverage_max)
    n_targets = max(1, int(round(len(patients) * coverage)))
    selected_patients = patients[:n_targets]

    half = len(selected_patients) // 2
    split_a = selected_patients[:half]
    split_b = selected_patients[half:]
    assignments = [(model.active_feeders[0], split_a), (model.active_feeders[1], split_b)]

    for nurse, patient_batch in assignments:
        for patient_id in patient_batch:
            patient = model.agent_index[patient_id]
            dedup_key = (tick, nurse.unique_id, patient_id, "feeding")
            if dedup_key in model._tick_pair_dedup:
                continue
            model._tick_pair_dedup.add(dedup_key)
            model.log_event(
                tick=tick,
                actor=nurse,
                target=patient,
                room_id=patient.room_id,
                event_type="feeding",
            )


def emit_ad_hoc_events(model, tick: int) -> None:
    """Random ad-hoc tasks during daytime."""
    if not is_tick_in_window(tick, model.dt_min, AD_HOC_WINDOW[0], AD_HOC_WINDOW[1]):
        return

    if model.rng.random() >= model.p_ad_hoc_tick:
        return

    n_events = model.rng.randint(0, model.ad_hoc_max_events_per_tick)
    for _ in range(n_events):
        staff_type = "nurse" if model.rng.random() < 0.75 else "doctor"
        if staff_type == "nurse":
            actor = model.rng.choice(model.nurses)
        else:
            actor = model.rng.choice(model.doctors)
        patient = model.rng.choice(model.patients)

        dedup_key = (tick, actor.unique_id, patient.unique_id, "ad_hoc")
        if dedup_key in model._tick_pair_dedup:
            continue
        model._tick_pair_dedup.add(dedup_key)
        model.log_event(
            tick=tick,
            actor=actor,
            target=patient,
            room_id=patient.room_id,
            event_type="ad_hoc",
        )


def emit_roommate_events(model, tick: int) -> None:
    """Low-rate patient-patient roommate event, sampled per room every hour."""
    ticks_per_hour = 60 // model.dt_min
    if tick % ticks_per_hour != 0:
        return

    for room_id, occupants in model.room_occupants.items():
        if len(occupants) < 2:
            continue
        if model.rng.random() >= model.p_roommate_event_per_room_per_hour:
            continue

        p1_id, p2_id = model.rng.sample(occupants, 2)
        p1 = model.agent_index[p1_id]
        p2 = model.agent_index[p2_id]
        model.log_event(
            tick=tick,
            actor=p1,
            target=p2,
            room_id=room_id,
            event_type="roommate",
        )


def emit_nurse_station_events(model, tick: int) -> None:
    """HCW-HCW coordination contacts around handovers and occasional day ticks."""
    in_handover = in_any_window(tick, model.dt_min, HANDOVER_WINDOWS)
    random_day = model.rng.random() < model.p_random_station_tick
    if not in_handover and not random_day:
        return

    n_events = 2 if in_handover else 1
    for _ in range(n_events):
        r = model.rng.random()
        if r < 0.6:
            a, b = model.rng.sample(model.nurses, 2)
        elif r < 0.9:
            a = model.rng.choice(model.nurses)
            b = model.rng.choice(model.doctors)
        else:
            a, b = model.rng.sample(model.doctors, 2)

        dedup_key = (tick, frozenset((a.unique_id, b.unique_id)), "nurse_station")
        if dedup_key in model._tick_pair_dedup:
            continue
        model._tick_pair_dedup.add(dedup_key)
        model.log_event(
            tick=tick,
            actor=a,
            target=b,
            room_id="nurse_station",
            event_type="nurse_station",
        )
