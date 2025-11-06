"""
Crane Simulation Project (Grades E–B)
Final Version — Constant Safe Height (Y=200), Straight Motion, Correct Vacuum Flow
Author: <Your Name>
"""

import time, json
from datetime import datetime
import pandas as pd
from pymodbus.client import ModbusTcpClient

# ----------------------------------------------------
# Modbus Setup
# ----------------------------------------------------
client = ModbusTcpClient('127.0.0.1')

def connect_client():
    if not client.connect():
        raise ConnectionError("❌ Could not connect to Modbus server")
    print("✅ Connected to Modbus server")

def close_client():
    client.close()
    print("🔌 Connection closed")

def read_reg(addr):
    r = client.read_holding_registers(address=addr, count=1)
    return r.registers[0]

def write_reg(addr, val):
    client.write_register(addr, val)
    print(f"[MODBUS] Wrote {val} → Address {addr}")

# ----------------------------------------------------
# Modbus Addresses
# ----------------------------------------------------
ADDR = {
    "setX": 1, "setY": 2, "vacuum": 3,
    "src1_sensor": 17, "src2_sensor": 18,
    "proc1_run": 4, "proc2_run": 5,
    "posX": 15, "posY": 16
}

# ----------------------------------------------------
# Constants
# ----------------------------------------------------
SAFE_Y = 200      # fixed travel height
PICK_Y = 82       # pickup / placement height
TOLERANCE = 3     # acceptable position tolerance

# ----------------------------------------------------
# Logging with pandas
# ----------------------------------------------------
log_df = pd.DataFrame(columns=["product_id", "type", "timestamp", "x", "y", "vacuum"])

def log_state(pid, seq_type, vac):
    global log_df
    x = read_reg(ADDR["posX"])
    y = read_reg(ADDR["posY"])
    t = datetime.now().isoformat(timespec='seconds')
    entry = {"product_id": pid, "type": seq_type, "timestamp": t, "x": x, "y": y, "vacuum": vac}
    log_df = pd.concat([log_df, pd.DataFrame([entry])], ignore_index=True)
    print(f"[LOG] {entry}")

def save_log():
    log_df.to_csv("crane_log.csv", index=False)
    print("📁 Log saved → crane_log.csv")

# ----------------------------------------------------
# Motion Helpers
# ----------------------------------------------------
def set_vacuum(v):
    write_reg(ADDR["vacuum"], v)
    time.sleep(0.25)

def wait_until_reached(target_x=None, target_y=None, timeout=5):
    """Wait until the crane finishes moving."""
    end = time.time() + timeout
    while time.time() < end:
        cx = read_reg(ADDR["posX"])
        cy = read_reg(ADDR["posY"])
        done_x = target_x is None or abs(cx - target_x) <= TOLERANCE
        done_y = target_y is None or abs(cy - target_y) <= TOLERANCE
        if done_x and done_y:
            return True
        time.sleep(0.05)
    print("⚠️ Timeout waiting for crane movement")
    return False

def pick_safe_height(curr_x, targ_x):
    """Always use constant travel height of 200."""
    return SAFE_Y

def move_safely(x_target=None, y_target=None, vacuum=0):
    """Perfect straight-line motion (no bouncing)."""
    curr_x = read_reg(ADDR["posX"])
    curr_y = read_reg(ADDR["posY"])
    safe_y = pick_safe_height(curr_x, x_target or curr_x)

    # 1️⃣ Lift to safe height if needed
    if curr_y < safe_y:
        write_reg(ADDR["setY"], safe_y)
        wait_until_reached(target_y=safe_y)
        time.sleep(0.1)

    # 2️⃣ Move horizontally
    if x_target is not None and abs(curr_x - x_target) > 2:
        write_reg(ADDR["setX"], x_target)
        wait_until_reached(target_x=x_target)
        time.sleep(0.1)

    # 3️⃣ Lower to target height
    if y_target is not None and y_target < safe_y:
        write_reg(ADDR["setY"], y_target)
        wait_until_reached(target_y=y_target)
        time.sleep(0.1)

    log_state(current_product_id, current_seq_type, vacuum)

# ----------------------------------------------------
# Run JSON Sequence
# ----------------------------------------------------
def run_sequence_from_json(path, seq_key, pid):
    with open(path) as f:
        data = json.load(f)
    seq = data[seq_key]
    acts = seq["actions"]
    global current_product_id, current_seq_type
    current_product_id, current_seq_type = pid, seq_key
    print(f"\n▶️ Running {seq['name']} (Product {pid})")

    vac = 0
    for step in acts:
        if "vacuum" in step:
            vac = int(step["vacuum"])
            set_vacuum(vac)
            log_state(pid, seq_key, vac)
        if "setX" in step or "setY" in step:
            x = step.get("setX")
            y = step.get("setY", SAFE_Y)
            move_safely(x, y, vac)
    print(f"✅ Finished Product {pid} ({seq_key})")

# ----------------------------------------------------
# Main Control Loop
# ----------------------------------------------------
def main_loop():
    pid = 0
    PATH = "crane_sequences.json"
    print("\nSystem ready — press 'Generate' in the simulation.\n")
    try:
        while True:
            s1 = read_reg(ADDR["src1_sensor"])
            s2 = read_reg(ADDR["src2_sensor"])
            if s1 == 1:
                pid += 1
                run_sequence_from_json(PATH, "type1", pid)
            elif s2 == 1:
                pid += 1
                run_sequence_from_json(PATH, "type2", pid)
            time.sleep(0.3)
    except KeyboardInterrupt:
        print("\n⏹️ Stopped manually.")
    finally:
        save_log()
        close_client()

# ----------------------------------------------------
# Entry Point
# ----------------------------------------------------
if __name__ == "__main__":
    connect_client()
    current_product_id = 0
    current_seq_type = "type1"
    main_loop()
