"""Pide la contraseña antes de mostrar la página."""
import hmac

import streamlit as st


def pedir_clave():
    if st.session_state.get("adentro"):
        return
    clave = st.text_input("Contraseña", type="password")
    if clave:
        if hmac.compare_digest(clave.encode(), st.secrets["APP_PASSWORD"].encode()):
            st.session_state["adentro"] = True
            st.rerun()
        st.error("Contraseña incorrecta")
    st.stop()  # sin contraseña no se ejecuta nada más
