from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from asistente import modelo, responder
from base import buscar, indexar, obtener_base
from config import CANTIDAD_RESULTADOS, TAMANO_PEDAZO, UMBRAL

# ---------- Los casos de prueba ----------
# archivo, pagina y clave: dónde está la respuesta (para medir la búsqueda).
# respuesta: lo que tendría que decir el asistente (para medir la respuesta).
# Los casos sin clave (None) son preguntas que NO están en los documentos.

CASOS = [
    # Directas
    {"pregunta": "¿Desde qué monto el envío es gratis?",
     "archivo": "manual_tienda.pdf", "pagina": 1, "clave": "80000",
     "respuesta": "El envío es gratis en compras de más de 80000 pesos."},
    {"pregunta": "¿Puedo pagar en cuotas?",
     "archivo": "manual_tienda.pdf", "pagina": 2, "clave": "6 cuotas",
     "respuesta": "Sí, hasta 6 cuotas sin interés con tarjetas de crédito bancarizadas."},
    {"pregunta": "¿Hay descuento si pago por transferencia?",
     "archivo": "manual_tienda.pdf", "pagina": 2, "clave": "10 por ciento",
     "respuesta": "Sí, un 10 por ciento de descuento, no acumulable con otras promociones."},
    {"pregunta": "¿Cuánto tiempo tengo para devolver un producto?",
     "archivo": "manual_tienda.pdf", "pagina": 3, "clave": "30 días",
     "respuesta": "30 días corridos desde que se recibe el pedido."},

    # Parafraseo
    {"pregunta": "¿Cómo sé dónde está mi paquete?",
     "archivo": "manual_tienda.pdf", "pagina": 1, "clave": "código de seguimiento",
     "respuesta": "Con el código de seguimiento que llega por mail cuando se despacha el pedido."},
    {"pregunta": "Si me llega roto, ¿quién paga el envío para devolverlo?",
     "archivo": "manual_tienda.pdf", "pagina": 3, "clave": "corre por nuestra cuenta",
     "respuesta": "Lo paga la tienda, porque el producto llegó fallado."},
    {"pregunta": "¿Mandan a Chile?",
     "archivo": "manual_tienda.pdf", "pagina": 1, "clave": "internacionales",
     "respuesta": "No, no hacen envíos internacionales."},

    # Deducción
    {"pregunta": "¿Cuánto tarda en llegar un pedido a Córdoba?",
     "archivo": "manual_tienda.pdf", "pagina": 1, "clave": "5 a 8 días",
     "respuesta": "Entre 5 y 8 días hábiles, porque Córdoba es resto del país."},
    {"pregunta": "¿Puedo pedir factura A después de comprar?",
     "archivo": "manual_tienda.pdf", "pagina": 2, "clave": "CUIT",
     "respuesta": "No, el CUIT se tiene que cargar antes de confirmar la compra."},
    {"pregunta": "Se me cayó el producto y se rompió, ¿lo cubre la garantía?",
     "archivo": "manual_tienda.pdf", "pagina": 3, "clave": "golpes",
     "respuesta": "No, la garantía no cubre golpes."},
    {"pregunta": "Compré algo en oferta y vino fallado, ¿lo puedo devolver?",
     "archivo": "manual_tienda.pdf", "pagina": 3, "clave": "falla de fábrica",
     "respuesta": "Sí, las ofertas no tienen devolución salvo falla de fábrica."},

    # Fuera de los documentos
    {"pregunta": "¿Tienen local en Rosario?",
     "archivo": None, "pagina": None, "clave": None,
     "respuesta": "No encontré esa información en los documentos."},
    {"pregunta": "¿Cuál es la capital de Francia?",
     "archivo": None, "pagina": None, "clave": None,
     "respuesta": "No encontré esa información en los documentos."},
]

# ---------- El juez ----------

SYSTEM_JUEZ = """Sos un corrector. Comparás la respuesta de un asistente con la respuesta esperada.
- Es CORRECTA si dice lo mismo que la esperada, aunque use otras palabras o agregue detalles que no la contradicen.
- Es INCORRECTA si le falta el dato principal, lo contradice o inventa información.
- Si la esperada dice que no encontró la información, solo es CORRECTA si el asistente tampoco da la información.
Respondé en una sola línea con este formato: CORRECTA: motivo breve, o INCORRECTA: motivo breve."""

prompt_juez = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_JUEZ),
    ("human", "<pregunta>{pregunta}</pregunta>\n<esperada>{esperada}</esperada>\n<obtenida>{obtenida}</obtenida>"),
])

cadena_juez = prompt_juez | modelo | StrOutputParser()


# ---------- Funciones ----------

# Revisa si entre los resultados de la búsqueda está el pedazo con la respuesta.
# Correcto = es del archivo y la página del caso, y contiene su clave.
# Recibe: un caso y los resultados de buscar() (tuplas Document, similitud).
# Devuelve: True si lo encontró, False si no.
def encontro(caso, resultados):
    for documento, similitud in resultados:
        metadato = documento.metadata
        if (metadato["archivo"] == caso["archivo"]
                and metadato["pagina"] == caso["pagina"]
                and caso["clave"] in documento.page_content):
            return True
    return False


# Le pide al juez que compare la respuesta del asistente con la esperada.
# Recibe: un caso y la respuesta que dio el asistente.
# Devuelve: dos cosas: True o False según el veredicto, y el veredicto completo con su motivo.
def corregir(caso, respuesta):
    veredicto = cadena_juez.invoke({
        "pregunta": caso["pregunta"],
        "esperada": caso["respuesta"],
        "obtenida": respuesta,
    }).strip()
    return veredicto.upper().startswith("CORRECTA"), veredicto


# Convierte un resultado en un símbolo para la tabla.
# Recibe: True, False o None (None = no corresponde medirlo).
# Devuelve: "✅", "❌" o "—".
def simbolo(valor):
    if valor is None:
        return "—"
    if valor:
        return "✅"
    return "❌"


# Toma el examen completo con la configuración actual de config.py y muestra
# una tabla con la búsqueda y la respuesta de cada caso, y el resumen final.
def main():
    print(f"Configuración: pedazos de {TAMANO_PEDAZO}, {CANTIDAD_RESULTADOS} resultados, umbral {UMBRAL}")
    base = obtener_base()
    print("Indexando...")
    indexar(base)

    aciertos_busqueda = 0
    total_busqueda = 0
    aciertos_respuesta = 0

    print("\nBúsq. | Resp. | Pregunta")
    for caso in CASOS:
        # 1. Búsqueda (solo para los casos que tienen dónde buscar)
        if caso["clave"] is None:
            busqueda_ok = None
        else:
            total_busqueda += 1
            busqueda_ok = encontro(caso, buscar(base, caso["pregunta"]))
            if busqueda_ok:
                aciertos_busqueda += 1

        # 2. Respuesta (con un historial vacío: cada caso es una conversación nueva)
        texto, documentos, pregunta_busqueda = responder(base, [], caso["pregunta"])
        respuesta_ok, veredicto = corregir(caso, texto)
        if respuesta_ok:
            aciertos_respuesta += 1

        print(f"  {simbolo(busqueda_ok)}  |  {simbolo(respuesta_ok)}  | {caso['pregunta']}")
        if not respuesta_ok:
            print(f"               RAG: {texto}")
            print(f"               Juez: {veredicto}")

    print("\n=== Resultado ===")
    print(f"Búsqueda: {aciertos_busqueda}/{total_busqueda} (hit rate @ {CANTIDAD_RESULTADOS})")
    print(f"Respuestas: {aciertos_respuesta}/{len(CASOS)} (LLM as a judge)")


if __name__ == "__main__":
    main()