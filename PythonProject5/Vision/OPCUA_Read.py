import threading
import time

from asyncua import ua                  # OPC UA data types
from asyncua.sync import Client         # synchronous OPC UA client

# ---------- PLC settings ----------
ENDPOINT = "opc.tcp://192.168.250.89:4840"                     # PLC adresse
NODES = {"product": 'ns=3;s="OPC_UA_PYTHON"."Chassis_True"',   # Bool. False = PCB & True = Kasse.
         "number": 'ns=3;s="OPC_UA_PYTHON"."QR"'}              # Int.
TYPES = {"product": ua.VariantType.Boolean, "number": ua.VariantType.Int16} #Datatyper

# ---------- Shared state (main thread writes, PLC thread reads) ----------
latest = {"product": None, "number": None}   # newest value per tag, None = nothing seen yet
status = {"text": "connecting..."}           # connection text shown on screen


def qr_number(qr_state):
    """QR text as Int16 if read within the last second, else None."""
    try:
        n = int(qr_state["text"])            # QR text must be a whole number
    except ValueError:
        return None
    fresh = time.time() - qr_state["time"] < 1.0           # read in the last second?
    return n if fresh and -2 ** 15 <= n < 2 ** 15 else None  # must fit in Int16


def update(is_pcb, number):
    """Called every frame. Stores new values; None means 'nothing new', so the old value stays."""
    for key, value in (("product", is_pcb), ("number", number)):
        if value is not None:
            latest[key] = value


def _run():
    """Background thread: connect to the PLC and write values when they change."""
    while True:                                            # reconnect forever
        try:
            client = Client(ENDPOINT, timeout=4)
            client.connect()
            status["text"] = "connected"
            nodes = {k: client.get_node(v) for k, v in NODES.items()}  #kig på hvert tag
            sent = {}                                      # værdi for hvert tag sendt til PLC
            while True:
                for key, value in latest.items():
                    if value is not None and value != sent.get(key):   # only write changes
                        nodes[key].write_value(ua.DataValue(ua.Variant(value, TYPES[key])))
                        sent[key] = value
                time.sleep(0.05)                           # check 20 times per second
        except Exception:                                  # lost connection, wrong tag, ...
            status["text"] = "not connected"
            time.sleep(5)                                  # wait, then reconnect


# Start the PLC thread when this file is imported. daemon=True: it stops with the program.
threading.Thread(target=_run, daemon=True).start()