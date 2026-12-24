""" Tests de la API: pedidos de mentira con TestClient, sin levantar el servidor """

import os

from fastapi.testclient import TestClient
from langchain_core.documents import Document

import api

cliente = TestClient(api.app)
HEADERS = {"X-API-Key": os.getenv("CLAVE_API", "")}


# Sin clave, /archivos tiene que responder 401.
def test_archivos_sin_clave():
    respuesta = cliente.get("/archivos")
    assert respuesta.status_code == 401

# Con una clave equivocada, /archivos tiene que responder 401.
def test_archivos_con_clave_incorrecta():
    respuesta = cliente.get("/archivos", headers={"X-API-Key": "una-clave-que-no-es"})
    assert respuesta.status_code == 401

# Con la clave correcta, /archivos tiene que listar el manual y algún pedazo.
def test_archivos_con_clave():
    respuesta = cliente.get("/archivos", headers=HEADERS)
    datos = respuesta.json()

    assert respuesta.status_code == 200
    assert "manual_tienda.pdf" in datos["archivos"]
    assert datos["cantidad_pedazos"] > 0


# Una pregunta vacía tiene que responder 422 (la frena el modelo Pregunta).
def test_preguntar_pregunta_vacia():
    respuesta = cliente.post("/preguntar", headers=HEADERS, json={"pregunta": ""})
    assert respuesta.status_code == 422


# Preguntar sobre un archivo que no está indexado tiene que responder 404.
def test_preguntar_archivo_inexistente():
    cuerpo = {"pregunta": "¿Hacen envíos?", "archivo": "no_existe.pdf"}
    respuesta = cliente.post("/preguntar", headers=HEADERS, json=cuerpo)

    assert respuesta.status_code == 404
    assert "no_existe.pdf" in respuesta.json()["detail"]

# --- /preguntar cuando todo sale bien, sin llamar a Claude ---

# Reemplazo de mentira de responder(): no llama a Claude.
# Recibe y devuelve lo mismo que el responder() de verdad:
# Recibe: la base, el historial (lista que modifica), la pregunta y el archivo.
# Devuelve: (texto, documentos, pregunta_busqueda), con un texto fijo que cita [1].
def responder_falso(base, historial, pregunta, archivo=None):
    texto = "El envío es gratis desde 80000 pesos [1]."
    documentos = [
        Document(page_content="El envío es gratis en compras superiores a 80000 pesos.",
                 metadata={"archivo": "manual_tienda.pdf", "pagina": 1}),
    ]
    historial.append({"role": "user", "content": pregunta})
    historial.append({"role": "assistant", "content": texto})
    return texto, documentos, pregunta

# Reemplazo de mentira de guardar_consulta(): no escribe en la base de datos.
# Recibe: lo mismo que guardar_consulta().
# Devuelve: un id fijo.
def guardar_consulta_falso(pregunta, respuesta, archivo, cantidad_fuentes):
    return 1

# Con responder() reemplazado, /preguntar tiene que armar bien la respuesta, las fuentes y el historial.
def test_preguntar_ok(monkeypatch):
    monkeypatch.setattr(api, "guardar_consulta", guardar_consulta_falso)
    monkeypatch.setattr(api, "responder", responder_falso)

    respuesta = cliente.post("/preguntar", headers=HEADERS, json={"pregunta": "¿El envío es gratis?"})
    datos = respuesta.json()

    assert respuesta.status_code == 200
    assert datos["respuesta"] == "El envío es gratis desde 80000 pesos [1]."
    assert datos["fuentes"] == [{
        "numero": 1,
        "archivo": "manual_tienda.pdf",
        "pagina": 1,
        "texto": "El envío es gratis en compras superiores a 80000 pesos.",
    }]
    assert len(datos["historial"]) == 2


# Reemplazo de mentira de responder() que falla, como si Claude no respondiera.
# Recibe: lo mismo que responder().
# No devuelve nada: siempre lanza un error.
def responder_que_falla(base, historial, pregunta, archivo=None):
    raise RuntimeError("Claude no respondió")


# Si responder() falla, /preguntar tiene que responder 500 con un mensaje claro.
def test_preguntar_cuando_falla_claude(monkeypatch):
    monkeypatch.setattr(api, "responder", responder_que_falla)

    respuesta = cliente.post("/preguntar", headers=HEADERS, json={"pregunta": "¿El envío es gratis?"})

    assert respuesta.status_code == 500
    assert respuesta.json()["detail"] == "No se pudo generar la respuesta"
    
# --- /indexar ---

# Sin clave, /indexar tiene que responder 401.
def test_indexar_sin_clave():
    archivos = {"archivo": ("prueba.pdf", b"%PDF-1.4 contenido falso", "application/pdf")}
    respuesta = cliente.post("/indexar", files=archivos)
    assert respuesta.status_code == 401


# Un archivo que no es PDF tiene que responder 400 y no guardarse.
def test_indexar_rechaza_lo_que_no_es_pdf(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "CARPETA_DOCUMENTOS", str(tmp_path))

    archivos = {"archivo": ("notas.txt", b"hola", "text/plain")}
    respuesta = cliente.post("/indexar", headers=HEADERS, files=archivos)

    assert respuesta.status_code == 400
    assert not (tmp_path / "notas.txt").exists()


# Reemplazo de mentira de indexar(): no calcula embeddings ni toca la base.
# Recibe: la base.
# Devuelve: una cantidad de pedazos fija.
def indexar_falso(base):
    return 99


# Un PDF válido se tiene que guardar en la carpeta de documentos y responder con la cantidad de pedazos.
def test_indexar_guarda_el_pdf(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "CARPETA_DOCUMENTOS", str(tmp_path))
    monkeypatch.setattr(api, "indexar", indexar_falso)

    contenido = b"%PDF-1.4 contenido falso"
    archivos = {"archivo": ("apunte.pdf", contenido, "application/pdf")}
    respuesta = cliente.post("/indexar", headers=HEADERS, files=archivos)

    assert respuesta.status_code == 200
    assert respuesta.json()["cantidad_pedazos"] == 99
    assert (tmp_path / "apunte.pdf").read_bytes() == contenido


# Un nombre con carpetas ("../") se tiene que guardar igual adentro de la carpeta de documentos.
def test_indexar_no_guarda_fuera_de_la_carpeta(monkeypatch, tmp_path):
    carpeta = tmp_path / "documentos"
    carpeta.mkdir()
    monkeypatch.setattr(api, "CARPETA_DOCUMENTOS", str(carpeta))
    monkeypatch.setattr(api, "indexar", indexar_falso)

    archivos = {"archivo": ("../escapar.pdf", b"%PDF-1.4", "application/pdf")}
    respuesta = cliente.post("/indexar", headers=HEADERS, files=archivos)

    assert respuesta.status_code == 200
    assert (carpeta / "escapar.pdf").exists()
    assert not (tmp_path / "escapar.pdf").exists()
    
# --- /consultas ---

# Sin clave, /consultas tiene que responder 401.
def test_consultas_sin_clave():
    respuesta = cliente.get("/consultas")
    assert respuesta.status_code == 401


# Un límite fuera de 1 a 100 tiene que responder 400.
def test_consultas_limite_invalido():
    respuesta_cero = cliente.get("/consultas", headers=HEADERS, params={"limite": 0})
    respuesta_grande = cliente.get("/consultas", headers=HEADERS, params={"limite": 101})

    assert respuesta_cero.status_code == 400
    assert respuesta_grande.status_code == 400


# /consultas tiene que pasarle el límite y el filtro a listar_consultas() y devolver lo que da.
def test_consultas_pasa_los_filtros(monkeypatch):
    recibidos = []

    def listar_que_anota(limite, solo_sin_fuentes=False):
        recibidos.append((limite, solo_sin_fuentes))
        return []

    monkeypatch.setattr(api, "listar_consultas", listar_que_anota)
    respuesta = cliente.get("/consultas", headers=HEADERS, params={"limite": 5, "solo_sin_fuentes": True})

    assert respuesta.status_code == 200
    assert respuesta.json() == {"consultas": []}
    assert recibidos == [(5, True)]