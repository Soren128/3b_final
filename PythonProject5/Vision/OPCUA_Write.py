import threading
import time

from asyncua import ua                  # OPC UA-datatyper
from asyncua.sync import Client         # synkron OPC UA-klient

# ---------- PLC-indstillinger ----------
ENDPOINT = "opc.tcp://192.168.250.89:4840"                     # PLC-adresse
NODES = {"product": 'ns=3;s="OPC_UA_PYTHON"."Chassis_True"',   # Bool. False = PCB & True = Kasse.
         "number": 'ns=3;s="OPC_UA_PYTHON"."QR"'}              # Int.
TYPES = {"product": ua.VariantType.Boolean, "number": ua.VariantType.Int16}   # Datatyper

# ---------- Delt tilstand (hovedtråden skriver, PLC-tråden læser) ----------
latest = {"product": None, "number": None}   # nyeste værdi pr. tag, None = intet set endnu
status = {"text": "connecting..."}           # forbindelsestekst der vises på skærmen


def qr_number(qr_state):
    """QR-tekst som Int16 hvis den er læst inden for det sidste sekund, ellers None."""
    try:
        n = int(qr_state["text"])            # QR-teksten skal være et helt tal
    except ValueError:
        return None
    fresh = time.time() - qr_state["time"] < 1.0           # læst inden for det sidste sekund?
    return n if fresh and -2 ** 15 <= n < 2 ** 15 else None  # skal kunne være i en Int16


def update(is_pcb, number):
    """Kaldes hvert billede. Gemmer nye værdier; None betyder 'intet nyt', så den gamle værdi bliver."""
    for key, value in (("product", is_pcb), ("number", number)):
        if value is not None:
            latest[key] = value


def _run():
    """Baggrundstråd: forbind til PLC'en og skriv værdier når de ændrer sig."""
    while True:                                            # genforbind for evigt
        try:
            client = Client(ENDPOINT, timeout=4)
            client.connect()
            status["text"] = "connected"
            nodes = {k: client.get_node(v) for k, v in NODES.items()}  # find hvert tag
            sent = {}                                      # værdi for hvert tag sendt til PLC
            while True:
                for key, value in latest.items():
                    if value is not None and value != sent.get(key):   # skriv kun ændringer
                        nodes[key].write_value(ua.DataValue(ua.Variant(value, TYPES[key])))
                        sent[key] = value
                time.sleep(0.05)                           # tjek 20 gange i sekundet
        except Exception:                                  # mistet forbindelse, forkert tag, ...
            status["text"] = "not connected"
            time.sleep(5)                                  # vent, og forbind derefter igen


# Start PLC-tråden når filen importeres. daemon=True: den stopper sammen med programmet.
threading.Thread(target=_run, daemon=True).start()