""" Interfaz web de chat-documentos: un cliente de la API hecho con Streamlit """

import os

import requests
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="Chateá con tus documentos", page_icon="📄")

load_dotenv()
URL_API = "http://127.0.0.1:8000"
HEADERS = {"X-API-Key": os.getenv("CLAVE_API")}


# Le pide a la API la lista de archivos indexados.
# Recibe: nada.
# Devuelve: el diccionario de la respuesta (archivos y cantidad_pedazos),
#           o None si algo falló (en ese caso, muestra el error en la página).
def pedir_archivos():
    try:
        respuesta = requests.get(f"{URL_API}/archivos", headers=HEADERS, timeout=10)
    except requests.exceptions.ConnectionError:
        st.error("No se pudo conectar con la API. ¿Está levantada?")
        return None
    except requests.exceptions.Timeout:
        st.error("La API tardó demasiado en responder.")
        return None

    if respuesta.status_code == 401:
        st.error("La clave de la API no es válida. Revisá CLAVE_API en el .env.")
        return None
    if respuesta.status_code != 200:
        st.error(f"La API respondió con un error ({respuesta.status_code}): {respuesta.text}")
        return None

    return respuesta.json()


# Sube un PDF a la API para que lo guarde y lo indexe.
# Recibe: el archivo que eligió la persona en st.file_uploader.
# Devuelve: el diccionario de la respuesta (archivos y cantidad_pedazos),
#           o None si algo falló (en ese caso, muestra el error en la página).
def subir_pdf(archivo_subido):
    archivos = {"archivo": (archivo_subido.name, archivo_subido.getvalue(), "application/pdf")}
    try:
        respuesta = requests.post(f"{URL_API}/indexar", headers=HEADERS, files=archivos, timeout=300)
    except requests.exceptions.ConnectionError:
        st.error("No se pudo conectar con la API. ¿Está levantada?")
        return None
    except requests.exceptions.Timeout:
        st.error("La API tardó demasiado en indexar.")
        return None

    if respuesta.status_code == 401:
        st.error("La clave de la API no es válida. Revisá CLAVE_API en el .env.")
        return None
    if respuesta.status_code != 200:
        st.error(f"La API respondió con un error ({respuesta.status_code}): {respuesta.text}")
        return None

    return respuesta.json()


# Le manda una pregunta a la API, junto con el historial y el archivo elegido.
# Recibe: la pregunta (texto), el historial (lista de diccionarios role/content)
#         y el archivo (texto, o None para buscar en todos).
# Devuelve: el diccionario de la respuesta (respuesta, fuentes e historial),
#           o None si algo falló (en ese caso, muestra el error en la página).
def preguntar_api(pregunta, historial, archivo):
    cuerpo = {"pregunta": pregunta, "historial": historial, "archivo": archivo}
    try:
        respuesta = requests.post(f"{URL_API}/preguntar", headers=HEADERS, json=cuerpo, timeout=60)
    except requests.exceptions.ConnectionError:
        st.error("No se pudo conectar con la API. ¿Está levantada?")
        return None
    except requests.exceptions.Timeout:
        st.error("La API tardó demasiado en responder. Probá de nuevo.")
        return None

    if respuesta.status_code == 401:
        st.error("La clave de la API no es válida. Revisá CLAVE_API en el .env.")
        return None
    if respuesta.status_code != 200:
        st.error(f"La API respondió con un error ({respuesta.status_code}): {respuesta.text}")
        return None

    return respuesta.json()


# Dibuja las fuentes debajo de una respuesta: cada una se despliega para ver el texto citado.
# Recibe: la lista de fuentes que devolvió la API (puede estar vacía).
# No devuelve nada: solo dibuja. Si no hay fuentes, muestra un aviso.
def mostrar_fuentes(fuentes):
    if not fuentes:
        st.warning("Esta respuesta no tiene fuentes.")
    for fuente in fuentes:
        titulo = f"[{fuente['numero']}] {fuente['archivo']}, pág. {fuente['pagina']}"
        with st.expander(titulo):
            st.write(fuente["texto"])


# "mensajes": todo lo que se ve en pantalla (con las fuentes de cada respuesta).
# "historial": lo que se le manda a la API (solo role y content, máximo 10).
if "mensajes" not in st.session_state:
    st.session_state["mensajes"] = []
if "historial" not in st.session_state:
    st.session_state["historial"] = []

# --- Barra lateral ---
with st.sidebar:
    st.header("Agregar un PDF")
    archivo_subido = st.file_uploader("Elegí un PDF", type=["pdf"])
    if archivo_subido is not None:
        if st.button("Subir e indexar"):
            with st.spinner("Subiendo e indexando (puede tardar)..."):
                resultado = subir_pdf(archivo_subido)
            if resultado is not None:
                st.success(f"Listo: {archivo_subido.name} ({resultado['cantidad_pedazos']} pedazos en total)")

    st.divider()
    st.header("Documentos")

    datos_archivos = pedir_archivos()
    opciones = ["todos"]
    if datos_archivos is not None:
        opciones = opciones + datos_archivos["archivos"]
        st.caption(f"{datos_archivos['cantidad_pedazos']} pedazos indexados")

    eleccion = st.selectbox("¿En qué archivo buscar?", opciones)
    st.write(f"Buscando en: **{eleccion}**")
    if eleccion == "todos":
        archivo = None
    else:
        archivo = eleccion

    if "archivo_anterior" not in st.session_state:
        st.session_state["archivo_anterior"] = eleccion

    if eleccion != st.session_state["archivo_anterior"]:
        st.session_state["mensajes"] = []
        st.session_state["historial"] = []
        st.session_state["archivo_anterior"] = eleccion

    if st.button("Conversación nueva"):
        st.session_state["mensajes"] = []
        st.session_state["historial"] = []

# --- Zona principal: el chat ---
st.title("📄 Chateá con tus documentos")

for mensaje in st.session_state["mensajes"]:
    with st.chat_message(mensaje["role"]):
        st.write(mensaje["content"])
        if "fuentes" in mensaje:
            mostrar_fuentes(mensaje["fuentes"])

pregunta = st.chat_input("Hacé una pregunta sobre los documentos")
if pregunta:
    with st.chat_message("user"):
        st.write(pregunta)

    with st.chat_message("assistant"):
        with st.spinner("Buscando en los documentos..."):
            datos = preguntar_api(pregunta, st.session_state["historial"], archivo)

        if datos is not None:
            st.write(datos["respuesta"])
            mostrar_fuentes(datos["fuentes"])

            st.session_state["mensajes"].append({"role": "user", "content": pregunta})
            st.session_state["mensajes"].append({"role": "assistant", "content": datos["respuesta"], "fuentes": datos["fuentes"]})
            st.session_state["historial"] = datos["historial"]