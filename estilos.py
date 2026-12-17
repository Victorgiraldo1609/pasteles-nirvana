"""Decoración de la página."""
from urllib.parse import quote

import streamlit as st


def aplicar_fondo():
    # Mosaico que se repite: (dibujo, x, y, giro)
    dibujos = [("🍌", 30, 45, -15), ("🍰", 110, 85, 10),
               ("🍎", 45, 145, 12), ("🥕", 125, 185, -10)]
    textos = "".join(
        f'<text x="{x}" y="{y}" font-size="38" transform="rotate({g} {x} {y})">{d}</text>'
        for d, x, y, g in dibujos)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="180" height="200">'
           f'<g opacity="0.6">{textos}</g></svg>')
    st.markdown(f"""<style>
    .stApp {{
        background-color: #FBE6E9;
        background-image: url("data:image/svg+xml,{quote(svg)}");
    }}
    /* La columna central queda lisa para leer sin cansar la vista */
    .block-container {{
        background: #FFF8F8;
        min-height: 100vh;
        box-shadow: 0 0 24px rgba(180, 89, 107, 0.18);
    }}
    </style>""", unsafe_allow_html=True)