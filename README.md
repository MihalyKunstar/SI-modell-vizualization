# Hospital Contact Network Prototype (Mesa, no infection)

Ez a projekt egy **1 napos, 5 perces lépésközű** (288 tick) kórházi kontaktus-szimulációt futtat MESA alapokon, **fertőzésmodellezés nélkül**.

## Fő paraméterek
- Betegek: 50 (`patient_0..patient_49`)
- Ápolók: 10 (`nurse_0..nurse_9`)
- Orvosok: 5 (`doctor_0..doctor_4`)
- Szobák: 13 db, fix kapacitással és 100% foglaltsággal:
  - `room_0..room_1`: 2 ágyas
  - `room_2..room_11`: 4 ágyas
  - `room_12`: 6 ágyas

## Eseménytípusok
- `nurse_round`
- `doctor_round`
- `feeding`
- `ad_hoc`
- `roommate`
- `nurse_station`

Minden esemény 1 kontaktusnak számít, alapértelmezett `duration_min=5` mezővel.

## Projektstruktúra
- `run_simulation.py` – belépési pont
- `requirements.txt`
- `src/agents.py`
- `src/model.py`
- `src/schedule_blocks.py`
- `src/utils_time.py`
- `src/io_utils.py`
- `src/viz.py`

## Környezet létrehozása (Windows + VS Code)
### venv
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### conda (opcionális)
```bash
conda create -n hospital_contacts python=3.11 -y
conda activate hospital_contacts
pip install -r requirements.txt
```

## Futtatás
```bash
python run_simulation.py --seed 42
```

## Kimenetek
A futás után az `outputs/` mappában:
- `outputs/visit_log.csv`
- `outputs/aggregated_edges.csv`
- `outputs/run_summary.csv`
- `outputs/figures/network.png`
- `outputs/figures/timeseries.png`
- `outputs/figures/degree_hist.png`
