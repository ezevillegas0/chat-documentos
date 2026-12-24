""" API de chat-documentos: el RAG atendiendo pedidos """

import logging
import os

from fastapi import FastAPI, HTTPException, UploadFile, Depends
from asistente import fuentes_citadas, responder
from base import archivos_indexados, contar_pedazos, indexar, obtener_base
from config import CARPETA_DOCUMENTOS
from seguridad import verificar_clave

from db import guardar_consulta, listar_consultas
from esquemas import Archivos, Consultas, Pregunta, Respuesta

# Configuracion como se muestran todos los mensajes del programa.
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logging.getLogger("watchfiles").setLevel(logging.WARNING)
# Objeto con el que vamos a escribir los mensajes.
logger = logging.getLogger(__name__)

app = FastAPI(title="Chateá con tus documentos")

# Se abre una sola vez, cuando arranca el servidor (igual que al principio de main.py).
logger.info("Abriendo la base...")
base = obtener_base()
if contar_pedazos(base) == 0:
    logger.info("La base está vacía: indexando los documentos")
    indexar(base)
logger.info(f"Base lista: {contar_pedazos(base)} pedazos")

# Responde una pregunta sobre los documentos, con el RAG de asistente.py.
# Recibe: la pregunta, el historial y, opcionalmente, el archivo donde buscar,
#         en el cuerpo del pedido.
# Devuelve: el texto de la respuesta, las fuentes citadas (lista vacía si no citó
#           ninguna) y el historial actualizado con esta pregunta y su respuesta.
#           Si el archivo no está indexado, responde 404.
@app.post("/preguntar", response_model=Respuesta, dependencies=[Depends(verificar_clave)])
def preguntar(pedido: Pregunta):
    logger.info(f"Pregunta recibida (archivo: {pedido.archivo}, historial: {len(pedido.historial)} mensajes)")
    logger.debug(f"Texto de la pregunta: {pedido.pregunta}")

    if pedido.archivo is not None and pedido.archivo not in archivos_indexados(base):
        logger.warning(f"Se pidió un archivo que no está indexado: {pedido.archivo}")
        raise HTTPException(status_code=404, detail=f"El archivo {pedido.archivo} no está indexado")

    historial = []
    for mensaje in pedido.historial:
        diccionario = {"role": mensaje.role, "content": mensaje.content}
        historial.append(diccionario)

    try:
        texto, documentos, pregunta_busqueda = responder(base, historial, pedido.pregunta, pedido.archivo)
    except Exception:
        logger.exception("Falló responder()")
        raise HTTPException(status_code=500, detail="No se pudo generar la respuesta")


    citadas = fuentes_citadas(texto, documentos)
    fuentes = []
    for numero, metadato in citadas:
        documento = documentos[numero - 1]
        fuente = {
            "numero": numero,
            "archivo": metadato["archivo"],
            "pagina": metadato["pagina"],
            "texto": documento.page_content,
        }
        fuentes.append(fuente)

    try:
        consulta_id = guardar_consulta(pedido.pregunta, texto, pedido.archivo, len(fuentes))
        logger.info(f"Consulta guardada con id {consulta_id}")
    except Exception:
        logger.exception("No se pudo guardar la consulta en el registro")

    logger.info(f"Respuesta enviada con {len(fuentes)} fuentes")
    return {"respuesta": texto, "fuentes": fuentes, "historial": historial}
        
    logger.info(f"Respuesta enviada con {len(fuentes)} fuentes")
    return {"respuesta": texto, "fuentes": fuentes, "historial": historial}

# Lista los archivos que hay en la base y cuántos pedazos hay en total.
# Recibe: nada.
# Devuelve: los nombres de los archivos indexados (lista vacía si la base está vacía)
#           y la cantidad total de pedazos.
@app.get("/archivos", response_model=Archivos, dependencies=[Depends(verificar_clave)])
def listar_archivos():
    nombres = archivos_indexados(base)
    cantidad = contar_pedazos(base)
    return {"archivos": nombres, "cantidad_pedazos": cantidad}

# Recibe un PDF, lo guarda en la carpeta de documentos y vuelve a indexar todo.
# Recibe: el archivo subido (no viene como JSON, sino como archivo).
# Devuelve: los archivos que quedaron en la base y la cantidad de pedazos.
#           Si el archivo no es un PDF, responde 400.
@app.post("/indexar", response_model=Archivos, dependencies=[Depends(verificar_clave)])
def subir_pdf(archivo: UploadFile):
    nombre_archivo = os.path.basename(archivo.filename or "") # Se queda con el nombre del archivo que puso el cliente
    if not nombre_archivo.lower().endswith(".pdf"):
        logger.warning(f"Se rechazó un archivo que no es PDF: {nombre_archivo}")
        raise HTTPException(status_code=400, detail="Solo se aceptan archivos PDF")

    contenido = archivo.file.read() # Lee todo el contenido en bytes
    ruta = os.path.join(CARPETA_DOCUMENTOS, nombre_archivo) # Junta nombre de la caprte y archivo para armar la direccion de donde se va a guardar.
    with open(ruta, "wb") as destino: # Abre/crea el archivo para escribir en el
        destino.write(contenido) # Escribir el contenido del archivo en bytes.

    logger.info(f"PDF guardado: {nombre_archivo}. Indexando...")
    cantidad = indexar(base)
    logger.info(f"Indexación terminada: {cantidad} pedazos")
    nombres = archivos_indexados(base)
    return {"archivos": nombres, "cantidad_pedazos": cantidad}

# Muestra las últimas consultas del registro, de la más nueva a la más vieja.
# Recibe (query): limite (20 si no se manda, máximo 100) y solo_sin_fuentes
#                 (False si no se manda): si es True, solo las que no tuvieron fuentes.
# Devuelve: la lista de consultas (vacía si no hay ninguna que cumpla).
#           Si limite está fuera de 1 a 100, responde 400.
@app.get("/consultas", response_model=Consultas, dependencies=[Depends(verificar_clave)])
def ver_consultas(limite: int = 20, solo_sin_fuentes: bool = False):
    if limite < 1 or limite > 100:
        raise HTTPException(status_code=400, detail="El límite tiene que estar entre 1 y 100")

    consultas = listar_consultas(limite, solo_sin_fuentes)
    return {"consultas": consultas}
        