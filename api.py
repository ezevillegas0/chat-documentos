""" API de chat-documentos: el RAG atendiendo pedidos """

from fastapi import FastAPI, HTTPException
from asistente import fuentes_citadas, responder
from base import archivos_indexados, contar_pedazos, indexar, obtener_base
from esquemas import Pregunta, Respuesta

app = FastAPI(title="Chateá con tus documentos")

# Se abre una sola vez, cuando arranca el servidor (igual que al principio de main.py).
base = obtener_base()
if contar_pedazos(base) == 0:
    indexar(base)

# Responde una pregunta sobre los documentos, con el RAG de asistente.py.
# Recibe: la pregunta, el historial y, opcionalmente, el archivo donde buscar,
#         en el cuerpo del pedido.
# Devuelve: el texto de la respuesta, las fuentes citadas (lista vacía si no citó
#           ninguna) y el historial actualizado con esta pregunta y su respuesta.
#           Si el archivo no está indexado, responde 404.
@app.post("/preguntar", response_model=Respuesta)
def preguntar(pedido: Pregunta):
    if pedido.archivo is not None and pedido.archivo not in archivos_indexados(base):
        raise HTTPException(status_code=404, detail=f"El archivo {pedido.archivo} no está indexado")

    historial = []
    for mensaje in pedido.historial:
        diccionario = {"role": mensaje.role, "content": mensaje.content}
        historial.append(diccionario)

    texto, documentos, pregunta_busqueda = responder(base, historial, pedido.pregunta, pedido.archivo)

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

    return {"respuesta": texto, "fuentes": fuentes, "historial": historial}