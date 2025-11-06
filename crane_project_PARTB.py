"""
Crane Simulation Project (Grades E–B)
Final Version — Constant Safe Height (Y=200), Straight Motion, Correct Vacuum Flow
Author: <Your Name>
"""

import time
import json
from datetime import datetime

import pandas as pd
from pymodbus.client import ModbusTcpClient

# ----------------------------------------------------
# Modbus Setup
# ----------------------------------------------------
client = ModbusTcpClient('127.0.0.1')


def connect_client():
    if not client.connect():
        raise ConnectionError("Could not connect to Modbus server")
    print("Connected to Modbus server")


def close_client():
    client.close()
    print("Connection closed")


def read_reg(addr):
    response = client.read_holding_registers(address=addr, count=1)
    if response is None or not hasattr(response, "registers"):
        raise RuntimeError("bad read response")
    return response.registers[0]


def write_reg(addr, val):
    response = client.write_register(addr, val)
    if response is None:
        raise RuntimeError("bad write response")
    print("Wrote", val, "to", addr)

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

# Default identifiers used by motion helpers; overwritten per sequence.
current_product_id = 0
current_seq_type = "type1"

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
    print("Log entry:", entry)

def save_log():
    log_df.to_csv("crane_log.csv", index=False)
    print("Log saved to crane_log.csv")

# ----------------------------------------------------
# Motion Helpers
# ----------------------------------------------------
def set_vacuum(v):
    write_reg(ADDR["vacuum"], v)
    time.sleep(0.25)


def wait_until_reached(target_x=None, target_y=None, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        cx = read_reg(ADDR["posX"])
        cy = read_reg(ADDR["posY"])
        ok_x = target_x is None or abs(cx - target_x) <= TOLERANCE
        ok_y = target_y is None or abs(cy - target_y) <= TOLERANCE
        if ok_x and ok_y:
            return True
        time.sleep(0.05)
    print("Timeout waiting for crane movement")
    return False


def move_safely(x_target=None, y_target=None, vacuum=0):
    curr_x = read_reg(ADDR["posX"])
    curr_y = read_reg(ADDR["posY"])
    safe_y = SAFE_Y

    if curr_y < safe_y:
        write_reg(ADDR["setY"], safe_y)
        wait_until_reached(target_y=safe_y)
        time.sleep(0.1)

    if x_target is not None and abs(curr_x - x_target) > 2:
        write_reg(ADDR["setX"], x_target)
        wait_until_reached(target_x=x_target)
        time.sleep(0.1)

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
    print("\nRunning", seq['name'], "for product", pid)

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
    print("Finished product", pid, "sequence", seq_key)

# ----------------------------------------------------
# Main Control Loop
# ----------------------------------------------------
def main_loop():
    pid = 0
    PATH = "crane_sequences.json"
    print("\nSystem ready. Press Generate in the simulation.\n")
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
        print("\nStopped manually.")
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
