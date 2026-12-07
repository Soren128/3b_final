import mysql.connector

# Opretter forbindelse til MySQL-databasen på denne computer
def get_connection():
    return mysql.connector.connect(
        host="localhost", port=3306, user="root", password="root", database="opcua_data"
    )

# Bygger SQL-sætningen til at indsætte en ny række
def make_insert_sql(columns):
    # Kolonnenavne sat sammen med komma imellem
    cols = ", ".join(f"`{c}`" for c in columns)
    # En pladsholder (%s) for hver kolonne
    marks = ", ".join(["%s"] * len(columns))
    # NOW() sætter tidspunktet ind automatisk i logged_at
    return f"INSERT INTO `opcua_log` (`logged_at`, {cols}) VALUES (NOW(), {marks})"

# Indsætter en række i tabellen
def insert_row(conn, sql, row):
    # Sender SQL og værdier til MySQL
    conn.cursor().execute(sql, row)
    # Gemmer ændringen permanent
    conn.commit()
