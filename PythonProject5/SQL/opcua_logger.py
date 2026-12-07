import asyncio
import mysql.connector
from asyncua import Client
from db_setup import get_connection, make_insert_sql, insert_row

ENDPOINT = "opc.tcp://192.168.250.89:4840"
POLL_INTERVAL = 1.0
LOG_ONLY_ON_CHANGE = True

NODES = {f'ns=3;s="OPC_UA_PYTHON"."SQL"[{i}]': f"SQL{i}" for i in range(5)}
COLUMNS = list(NODES.values())
INSERT_SQL = make_insert_sql(COLUMNS)

def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

async def main():
    try:
        conn = get_connection(COLUMNS)
    except mysql.connector.Error as e:
        print(f"Could not connect to MySQL: {e}")
        return

    try:
        async with Client(url=ENDPOINT, timeout=10) as client:
            nodes = {col: client.get_node(nid) for nid, col in NODES.items()}
            last = None
            while True:
                values = {}
                for col, node in nodes.items():
                    try:
                        values[col] = to_int(await node.read_value())
                    except Exception as e:
                        print(f"Read error on {col}: {e!r}")
                        values[col] = None

                if not (LOG_ONLY_ON_CHANGE and values == last):
                    last = values
                    print(values)
                    await asyncio.to_thread(insert_row, conn, INSERT_SQL, tuple(values.values()))
                await asyncio.sleep(POLL_INTERVAL)
    except (asyncio.TimeoutError, OSError) as e:
        print(f"Could not reach the OPC UA server: {e!r}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stopped")
