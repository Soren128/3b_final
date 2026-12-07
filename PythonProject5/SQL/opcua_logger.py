import asyncio
from asyncua import Client
from db_setup import get_connection, make_insert_sql, insert_row

# Adressen til OPC UA-serveren (PLC'en)
ENDPOINT = "opc.tcp://192.168.250.89:4840"

# Kobler hver node til et kolonnenavn: SQL[0] -> SQL0 osv.
NODES = {f'ns=3;s="OPC_UA_PYTHON"."SQL"[{i}]': f"SQL{i}" for i in range(5)}

# Liste med kolonnenavnene (SQL0 til SQL4)
COLUMNS = list(NODES.values())

# Bygger SQL-sætningen én gang og bruger den hver gang
INSERT_SQL = make_insert_sql(COLUMNS)

async def main():
    # Forbinder til MySQL
    conn = get_connection()

    # Forbinder til OPC UA-serveren
    async with Client(url=ENDPOINT) as client:
        # Henter et node-objekt for hver node
        nodes = [client.get_node(nid) for nid in NODES]

        # Gemmer de forrige værdier, så ændringer kan opdages
        last = None

        # Kører for altid
        while True:
            # Læser alle noder og laver værdierne om til heltal
            values = tuple([int(await n.read_value()) for n in nodes])

            # Gemmer kun hvis mindst én værdi er ændret
            if values != last:
                last = values
                # Skriver værdierne til databasen
                insert_row(conn, INSERT_SQL, values)

            # Venter 1 sekund før næste aflæsning
            await asyncio.sleep(1)

# Starter programmet
asyncio.run(main())
