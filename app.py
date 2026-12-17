"""La interfaz: lo que ve tu novia."""
import basedatos as bd
from datetime import date
from seguridad import pedir_clave
import streamlit as st


from estilos import aplicar_fondo

SABORES = ["Zanahoria", "Banano", "Brownie"]
PRECIO_UNIDAD = 4000
METODOS = ["Efectivo", "Transferencia Nequi", "Transferencia Bancolombia"]

st.set_page_config(page_title="Pasteles Nirvana", page_icon="logo.png")
bd.crear_tablas()
aplicar_fondo()
pedir_clave()


def pesos(valor):
    return f"{valor:,.0f} pesos".replace(",", ".")


def dia(texto):
    """2026-12-20 -> 20/12/2026"""
    return date.fromisoformat(texto).strftime("%d/%m/%Y")


def terminar(mensaje):
    """Recarga la página para actualizar todas las pestañas."""
    st.session_state["aviso"] = mensaje
    st.rerun()


def tabla(pedidos, seleccionable=False):
    if not pedidos:
        st.info("No hay pedidos aquí.")
        return
    filas = (
        [{"Cliente": p["nombre"], "Teléfono": p["telefono"],
          "Torta": p["descripcion"], "Cantidad": p["cantidad"],
          "Entrega": dia(p["fecha_entrega"]), "Precio": pesos(p["precio_total"]),
          "Debe": pesos(p["precio_total"] - p["pagado"])}
         for p in pedidos])
    if not seleccionable:
        st.dataframe(filas, hide_index=True)
        return
    filas.append({
        "Cliente": "TOTAL", "Teléfono": "", "Torta": "",
        "Cantidad": sum(p["cantidad"] for p in pedidos), "Entrega": "",
        "Precio": pesos(sum(p["precio_total"] for p in pedidos)),
        "Debe": pesos(sum(p["precio_total"] - p["pagado"] for p in pedidos))})
    return fila_elegida(filas, pedidos)


def fila_elegida(filas, registros, **opciones):
    """Muestra una tabla y devuelve el registro de la fila marcada."""
    # La clave cambia si cambian los registros, así se borra la selección
    clave = "-".join(str(r["id"]) for r in registros)
    evento = st.dataframe(filas, hide_index=True, key=f"sel_{clave}_{len(filas[0])}",
                          on_select="rerun", selection_mode="single-row",
                          **opciones)
    marcadas = evento.selection.rows
    # La fila TOTAL no es un registro, así que se ignora
    if marcadas and marcadas[0] < len(registros):
        return registros[marcadas[0]]
    return None


if "aviso" in st.session_state:
    st.toast(st.session_state.pop("aviso"))

pedidos = bd.listar_pedidos()
por_id = {p["id"]: p for p in pedidos}
deben = [p for p in pedidos if p["pagado"] < p["precio_total"]]


def nombre_pedido(i):
    p = por_id[i]
    return f"{p['nombre']}: {p['descripcion']} ({dia(p['fecha_entrega'])})"


col_logo, col_titulo = st.columns([1, 4], vertical_alignment="center")
col_logo.image("logo.png", width=110)
col_titulo.title("Pasteles Nirvana")
col_titulo.caption("Pasteles y postres caseros, hechos con amor")

t_nuevo, t_pedidos, t_pagos, t_entregas, t_insumos, t_resumen = st.tabs(
    ["🎂 Nuevo", "📋 Pedidos", "💰 Pagos", "🚚 Entregas", "🧺 Insumos", "📊 Resumen"])

with t_nuevo:
    # Al guardar cambia "n": los campos se crean de nuevo, ya vacíos
    n = st.session_state.get("n", 0)
    nombre = st.text_input("Nombre del cliente", key=f"nombre_{n}")
    telefono = st.text_input("Teléfono (opcional)", key=f"telefono_{n}")
    sabor = st.radio("Sabor", SABORES, index=None, horizontal=True,
                     key=f"sabor_{n}")
    cantidad = st.number_input("Cantidad", min_value=1, step=1, key=f"cantidad_{n}")
    fecha = st.date_input("Fecha de entrega", format="DD/MM/YYYY", key=f"fecha_{n}")
    precio = cantidad * PRECIO_UNIDAD
    st.metric("Precio total", pesos(precio))
    if st.button("Guardar pedido", type="primary", use_container_width=True):
        if nombre.strip() and sabor:
            bd.guardar_pedido(nombre.strip(), telefono.strip(), sabor,
                              cantidad, fecha.isoformat(), precio)
            st.session_state["n"] = n + 1
            terminar("Pedido guardado")
        else:
            st.error("Falta el nombre o el sabor.")

with t_pedidos:
    if pedidos:
        st.caption("Para eliminar, marca la casilla a la izquierda del pedido.")
    p = tabla(pedidos, seleccionable=True)
    if p:
        with st.popover("🗑️ Eliminar pedido"):
            st.write(f"Se borrará {nombre_pedido(p['id'])} y sus pagos.")
            if st.button("Sí, eliminar", type="primary"):
                bd.eliminar_pedido(p["id"])
                terminar("Pedido eliminado")

with t_pagos:
    st.subheader("Pendientes de pago")
    tabla(deben)
    if deben:
        elegido = st.selectbox("¿Quién pagó?", [p["id"] for p in deben],
                               format_func=nombre_pedido)
        falta = por_id[elegido]["precio_total"] - por_id[elegido]["pagado"]
        monto = st.number_input(f"Abono (debe {pesos(falta)})",
                                min_value=0, max_value=falta, step=1000,
                                key=f"abono_{elegido}")
        metodo = st.radio("¿Cómo pagó?", METODOS, index=None,
                          key=f"metodo_{elegido}")
        if st.button("Registrar pago", type="primary",
                     disabled=monto == 0 or metodo is None):
            bd.ejecutar(
                "INSERT INTO pagos (pedido_id, monto, fecha, metodo) VALUES (?, ?, ?, ?)",
                (elegido, monto, date.today().isoformat(), metodo))
            terminar("Pago registrado")
    st.subheader("Ya pagaron")
    tabla([p for p in pedidos if p["pagado"] >= p["precio_total"]])

    historial = bd.consultar("""
        SELECT c.nombre, g.monto, g.metodo, g.fecha
        FROM pagos g
        JOIN pedidos p ON p.id = g.pedido_id
        JOIN clientes c ON c.id = p.cliente_id
        ORDER BY g.id DESC
    """)
    if historial:
        st.subheader("Historial de pagos")
        st.dataframe([{"Cliente": h["nombre"], "Valor": pesos(h["monto"]),
                       "Método": h["metodo"], "Fecha": dia(h["fecha"])}
                      for h in historial], hide_index=True)

with t_entregas:
    st.subheader("Por entregar")
    faltan = [p for p in pedidos if not p["entregado"]]
    tabla(faltan)
    if faltan:
        elegido = st.selectbox("Pedido entregado", [p["id"] for p in faltan],
                               format_func=nombre_pedido)
        if st.button("Marcar como entregado", type="primary"):
            bd.ejecutar("UPDATE pedidos SET entregado = 1 WHERE id = ?", (elegido,))
            terminar("Entrega registrada")
    st.subheader("Entregas realizadas")
    tabla([p for p in pedidos if p["entregado"]])

with t_insumos:
    with st.form("nuevo_insumo", clear_on_submit=True):
        que = st.text_input("¿Qué compraste?")
        costo = st.number_input("Costo (pesos)", min_value=0, step=1000)
        if st.form_submit_button("Guardar compra"):
            if que.strip() and costo > 0:
                bd.ejecutar(
                    "INSERT INTO insumos (descripcion, costo, fecha) VALUES (?, ?, ?)",
                    (que.strip(), costo, date.today().isoformat()))
                terminar("Compra guardada")
            else:
                st.error("Falta la descripción o el costo.")
    compras = bd.consultar("SELECT id, fecha, descripcion, costo FROM insumos ORDER BY fecha DESC")
    if compras:
        st.caption("Para eliminar, marca la casilla a la izquierda de la compra.")
        c = fila_elegida(compras, compras,
                         column_order=["fecha", "descripcion", "costo"])
        if c:
            with st.popover("🗑️ Eliminar compra"):
                st.write(f"Se borrará {c['descripcion']}: {pesos(c['costo'])}.")
                if st.button("Sí, eliminar", type="primary", key="borrar_compra"):
                    bd.ejecutar("DELETE FROM insumos WHERE id = ?", (c["id"],))
                    terminar("Compra eliminada")

with t_resumen:
    st.button("🔄 Actualizar")
    ventas = sum(p["precio_total"] for p in pedidos)
    cobrado = sum(p["pagado"] for p in pedidos)
    gastos = sum(c["costo"] for c in compras)

    a, b = st.columns(2)
    a.metric("Vendido", pesos(ventas))
    b.metric("Cobrado", pesos(cobrado))
    if deben:  # solo aparece si alguien no ha pagado
        with b.expander(f"Falta por cobrar: {pesos(ventas - cobrado)}"):
            for p in deben:
                st.write(f"**{p['nombre']}** ({p['descripcion']}): "
                         f"{pesos(p['precio_total'] - p['pagado'])}")

    c, d = st.columns(2)
    c.metric("Ganancia esperada", pesos(ventas - gastos))
    d.metric("Insumos", pesos(gastos))

    st.subheader("Dinero recibido")
    por_metodo = {f["metodo"]: f["total"] for f in bd.consultar(
        "SELECT metodo, SUM(monto) AS total FROM pagos GROUP BY metodo")}
    for columna, metodo in zip(st.columns(3), METODOS):
        columna.metric(metodo.replace("Transferencia ", ""),
                       pesos(por_metodo.get(metodo, 0)))
    if "Sin registrar" in por_metodo:
        st.caption(f"Pagos sin método registrado: {pesos(por_metodo['Sin registrar'])}")

    st.metric("Tortas encargadas", sum(p["cantidad"] for p in pedidos))