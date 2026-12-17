"""Todo lo que habla con la base de datos (PostgreSQL en Neon)."""
from datetime import date

import psycopg
import streamlit as st
from psycopg.rows import dict_row


def conectar():
    # "with conectar() as con" guarda los cambios y cierra al terminar
    return psycopg.connect(st.secrets["DATABASE_URL"], row_factory=dict_row)


def ejecutar(sql, datos=()):
    with conectar() as con:
        con.execute(sql.replace("?", "%s"), datos)  # Postgres usa %s


def consultar(sql, datos=()):
    with conectar() as con:
        filas = con.execute(sql.replace("?", "%s"), datos).fetchall()
    # Postgres devuelve fechas; app.py las espera como texto
    return [{k: v.isoformat() if isinstance(v, date) else v
             for k, v in f.items()} for f in filas]


def crear_tablas():
    """Ya las creaste en el SQL Editor de Neon."""


def listar_pedidos():
    return consultar("""
        SELECT p.id, c.nombre, c.telefono, p.descripcion, p.cantidad,
               p.fecha_entrega, p.precio_total, p.entregado,
               COALESCE(SUM(g.monto), 0) AS pagado
        FROM pedidos p
        JOIN clientes c ON c.id = p.cliente_id
        LEFT JOIN pagos g ON g.pedido_id = p.id
        GROUP BY p.id, c.id
        ORDER BY p.fecha_entrega
    """)


def guardar_pedido(nombre, telefono, descripcion, cantidad, fecha, precio):
    with conectar() as con:  # cliente y pedido se guardan juntos, o ninguno
        if telefono:
            fila = con.execute(
                "SELECT id FROM clientes WHERE nombre = %s AND telefono = %s",
                (nombre, telefono)).fetchone()
        else:
            fila = con.execute(
                "SELECT id FROM clientes WHERE nombre = %s", (nombre,)).fetchone()
        if not fila:
            fila = con.execute(
                "INSERT INTO clientes (nombre, telefono) VALUES (%s, %s) RETURNING id",
                (nombre, telefono)).fetchone()
        con.execute(
            """INSERT INTO pedidos (cliente_id, descripcion, cantidad,
               fecha_entrega, precio_total) VALUES (%s, %s, %s, %s, %s)""",
            (fila["id"], descripcion, cantidad, fecha, precio))


def eliminar_pedido(pedido_id):
    with conectar() as con:
        con.execute("DELETE FROM pagos WHERE pedido_id = %s", (pedido_id,))
        con.execute("DELETE FROM pedidos WHERE id = %s", (pedido_id,))
