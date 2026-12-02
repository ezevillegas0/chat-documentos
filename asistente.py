""" RAG con memoria

sabe responder una pregunta: reformula, busca (pidiéndoselo a base.py), le pregunta a Claude, guarda el historial y dice qué fuentes se citaron. 

"""

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from base import buscar
from config import MAX_MENSAJES, MAX_TOKENS, MODELO_CLAUDE

load_dotenv()

NO_ENCONTRE = "No encontré esa información en los documentos."

SYSTEM = """Sos un asistente que responde preguntas sobre los documentos del usuario. Respondés en español, de forma clara y breve.

Reglas:
- Respondé únicamente con la información de los documentos que te paso. No uses conocimiento propio.
- Si los documentos no tienen la respuesta, decí: "No encontré esa información en los documentos." No inventes.
- Después de cada dato, indicá entre corchetes el número del documento del que lo sacaste, por ejemplo [1].
- Si la pregunta tiene varias partes, respondé cada una por separado."""

SYSTEM_REFORMULAR = """Tu tarea es reescribir la última pregunta del usuario para que se entienda sola, sin leer la conversación.
- Reemplazá palabras como "eso", "ahí" o "y si..." por aquello a lo que se refieren.
- Si la pregunta ya se entiende sola, devolvela igual.
- Respondé solo con la pregunta reescrita, sin explicaciones."""

# ---------- Las piezas de LangChain (se arman una sola vez) ----------

modelo = ChatAnthropic(model=MODELO_CLAUDE, max_tokens=MAX_TOKENS)

# Molde para responder: reglas + conversación anterior + documentos y pregunta actual
prompt_respuesta = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    MessagesPlaceholder("historial"),
    ("human", "<documentos>\n{documentos}</documentos>\n\nPregunta: {pregunta}"),
])

# Molde para reformular: reglas + la conversación como texto + la última pregunta
prompt_reformular = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_REFORMULAR),
    ("human", "<conversacion>\n{conversacion}</conversacion>\n\nÚltima pregunta: {pregunta}"),
])

cadena_respuesta = prompt_respuesta | modelo | StrOutputParser()
cadena_reformular = prompt_reformular | modelo | StrOutputParser()


# ---------- Funciones ----------

# Convierte los pedazos encontrados en el texto numerado que va en el prompt.
# Recibe: una lista de Documents.
# Devuelve: un texto como "[1] texto del primero\n\n[2] texto del segundo\n\n".
def formatear_documentos(documentos):
    texto = ""
    for numero, documento in enumerate(documentos, start=1):
        texto = texto + f"[{numero}] {documento.page_content}\n\n"
    return texto

# Convierte una pregunta de seguimiento en una que se entiende sola, para que la búsqueda funcione.
# Recibe: el historial y la pregunta.
# Devuelve: la pregunta reescrita. En la primera pregunta (sin historial), la devuelve igual.
def reformular(historial, pregunta):
    if not historial:
        return pregunta

    conversacion = ""
    for mensaje in historial:
        conversacion = conversacion + f"{mensaje['role']}: {mensaje['content']}\n"

    pregunta_reescrita = cadena_reformular.invoke({
        "conversacion": conversacion,
        "pregunta": pregunta,
    })
    return pregunta_reescrita.strip()

# Responde una pregunta con el RAG completo, y guarda el turno en el historial.
# Pasos: reformular, buscar, preguntarle a Claude, guardar.
# Recibe: la base, el historial (se modifica), la pregunta y, opcionalmente,
#         un archivo para buscar solo en él.
# Devuelve: tres cosas:
#   - el texto de la respuesta
#   - la lista de Documents que recibió Claude (vacía si no encontró nada)
#   - la pregunta con la que se buscó (la reformulada)
def responder(base, historial, pregunta, archivo=None):
    # 1. Reformular, solo para buscar
    pregunta_busqueda = reformular(historial, pregunta)

    # 2. Buscar y quedarse con los Documents (sin la similitud)
    resultados = buscar(base, pregunta_busqueda, archivo)
    documentos = [documento for documento, similitud in resultados]

    # 3. Responder: sin pedazos, no se llama a Claude
    if not documentos:
        texto = NO_ENCONTRE
    else:
        texto = cadena_respuesta.invoke({
            "historial": historial,
            "documentos": formatear_documentos(documentos),
            "pregunta": pregunta,
        })

    # 4. Guardar el turno SIN documentos, y quedarse con los últimos mensajes
    historial.append({"role": "user", "content": pregunta})
    historial.append({"role": "assistant", "content": texto})
    del historial[:-MAX_MENSAJES]

    return texto, documentos, pregunta_busqueda

# Se queda con las fuentes que Claude citó en su respuesta.
# Devuelve: una lista de tuplas (número, metadatos), solo de los que aparecen como [n] en el texto.
def fuentes_citadas(texto, documentos):
    citadas = []
    for numero, documento in enumerate(documentos, start=1):
        if f"[{numero}]" in texto:
            citadas.append((numero, documento.metadata))
    return citadas