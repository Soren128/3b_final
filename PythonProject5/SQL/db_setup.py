import mysql.connector

CFG = dict(host="localhost", port=3306, user="root", password="root")
DB_NAME = "opcua_data"
TABLE_NAME = "opcua_log"

def get_connection(columns):
    """Connect to MySQL and create the database/table (adds missing columns)."""
    tmp = mysql.connector.connect(**CFG)
    tmp.cursor().execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
    tmp.close()

    conn = mysql.connector.connect(**CFG, database=DB_NAME)
    cur = conn.cursor()
    defs = ", ".join(f"`{c}` INT NULL" for c in columns)
    cur.execute(
        f"CREATE TABLE IF NOT EXISTS `{TABLE_NAME}` ("
        f"`log_id` BIGINT AUTO_INCREMENT PRIMARY KEY, "
        f"`logged_at` DATETIME(3) NOT NULL, {defs}, "
        f"INDEX `idx_logged_at` (`logged_at`))"
    )

    cur.execute(f"SHOW COLUMNS FROM `{TABLE_NAME}`")
    existing = {row[0] for row in cur.fetchall()}
    for c in columns:
        if c not in existing:
            cur.execute(f"ALTER TABLE `{TABLE_NAME}` ADD COLUMN `{c}` INT NULL")
    conn.commit()
    return conn

def make_insert_sql(columns):
    cols = ", ".join(f"`{c}`" for c in columns)
    marks = ", ".join(["%s"] * len(columns))
    return f"INSERT INTO `{TABLE_NAME}` (`logged_at`, {cols}) VALUES (NOW(3), {marks})"

def insert_row(conn, sql, row):
    try:
        conn.ping(reconnect=True, attempts=3, delay=2)
        conn.cursor().execute(sql, row)
        conn.commit()
    except mysql.connector.Error as e:
        print(f"MySQL insert error: {e}")
