# Crane Simulation Control over Modbus TCP

Python control software for a simulated gantry crane in an automated production cell. The crane moves parts between sources, process stations and a sink, using a vacuum gripper. It talks to the simulator over **Modbus TCP**, the protocol widely used in industrial automation (PLCs and field devices).

Course project in the M.Sc. AI and Automation programme at University West, Sweden. Graded A. Both parts are in this repository.

## What it does

### Part A: manual teach pendant (`crane_project_PARTA.py`)
- Tkinter GUI with arrow buttons to jog the crane in X and Y
- Live position readout from the crane's holding registers
- Saves taught positions and exports them to `crane_positions.json`
- Waits and reconnects automatically until the simulator is running

### Part B: automated production sequences (`crane_project_PARTB.py`)
- Watches the source sensors and starts the right sequence when a part arrives
- Sequences are data-driven and loaded from `crane_sequences.json`:
  - **Type 1:** Source 1 → Process 1 → Sink
  - **Type 2:** Source 2 → Process 2 → Process 1 → Sink
- Safe motion: the crane always travels at a fixed safe height (Y = 200) and only lowers at the pick/place height (Y = 82), with a position tolerance check before each step
- Vacuum gripper control timed to pick and release
- Logs every step (product ID, sequence type, timestamp, X, Y, vacuum state) to `crane_log.csv` with pandas

## Modbus register map

| Register | Signal |
|----------|--------|
| 1, 2 | Target X, target Y |
| 3 | Vacuum on/off |
| 4, 5 | Process 1 / Process 2 run |
| 15, 16 | Actual X, actual Y |
| 17, 18 | Source 1 / Source 2 part sensors |

## How to run

1. Start the crane simulator (Modbus TCP server on `127.0.0.1:502`).
2. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run either part:
   ```bash
   python crane_project_PARTA.py   # manual GUI
   python crane_project_PARTB.py   # automated sequences
   ```

## Tech stack

Python · pymodbus (Modbus TCP) · Tkinter · pandas · JSON-configured sequences
