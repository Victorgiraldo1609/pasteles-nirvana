"""Copia los datos de pasteleria.db a Neon. Se ejecuta UNA sola vez."""
import sqlite3

from basedatos import conectar

TABLAS = ["clientes", "pedidos", "pagos", "insumos"]  # el orden importa

local = sqlite3.connect("file:pasteleria.db?mode=ro", uri=True)  # solo lectura
local.row_factory = sqlite3.Row

with conectar() as nube:  # si algo falla, no se copia nada
    if nube.execute("SELECT COUNT(*) AS n FROM clientes").fetchone()["n"]:
        raise SystemExit("Neon ya tiene datos. No copié nada.")
    for tabla in TABLAS:
        filas = local.execute(f"SELECT * FROM {tabla}").fetchall()
        for f in filas:
            columnas = ", ".join(f.keys())
            marcas = ", ".join(["%s"] * len(f.keys()))
            nube.execute(f"INSERT INTO {tabla} ({columnas}) VALUES ({marcas})", tuple(f))
        # El siguiente id debe continuar después del mayor copiado
        nube.execute(
            f"SELECT setval(pg_get_serial_sequence('{tabla}', 'id'), "
            f"COALESCE(MAX(id), 0) + 1, false) FROM {tabla}")
        print(f"{tabla}: {len(filas)} filas copiadas")
