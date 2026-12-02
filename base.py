""" Archivo que habla con ChromaDB """

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from cargar import cargar_carpeta
from config import CANTIDAD_RESULTADOS, CARPETA_BASE, COLECCION, MODELO_EMBEDDINGS, UMBRAL

# Abre la colección de ChromaDB (o la crea si no existe), con el modelo de embeddings y la similitud coseno de config.py.
# Devuelve: el vector store de LangChain, el "control remoto" para guardar y buscar.
def obtener_base():
    embeddings = HuggingFaceEmbeddings(model_name=MODELO_EMBEDDINGS)

    base = Chroma(
        collection_name=COLECCION,
        embedding_function=embeddings,
        persist_directory=CARPETA_BASE,
        collection_configuration={"hnsw": {"space": "cosine"}},
    )
    return base

# Vacía la colección y vuelve a cargar todos los PDFs de la carpeta de documentos.
# Devuelve: la cantidad de pedazos guardados (0 si la carpeta no tiene PDFs con texto).
def indexar(base):
    pedazos = cargar_carpeta()

    base.reset_collection()
    if pedazos:
        base.add_documents(pedazos)
    return len(pedazos)

# Cuenta los pedazos guardados en la base.
# Devuelve: un número. 0 significa que la base está vacía y hay que indexar.
def contar_pedazos(base):
    return len(base.get()["ids"])

# Arma la lista de archivos que hay en la base, sin repetir.
# Devuelve: una lista ordenada de nombres de archivo, por ejemplo ["apunte.pdf", "manual_tienda.pdf"].
def archivos_indexados(base):
    nombres = set()
    for metadato in base.get()["metadatas"]:
        nombres.add(metadato["archivo"])
    return sorted(nombres)

# Busca los pedazos más parecidos a una pregunta, usando la cantidad y el umbral de config.py.
# Devuelve: una lista de tuplas (Document, similitud), de la más parecida a la menos.
# Si ninguno supera el umbral, devuelve una lista vacía.
def buscar(base, pregunta, archivo=None): # Opcional el nombre del archivo
    filtro = None
    if archivo is not None:
        filtro = {"archivo": archivo}

    return base.similarity_search_with_relevance_scores(
        pregunta,
        k=CANTIDAD_RESULTADOS,
        score_threshold=UMBRAL,
        filter=filtro,
    )

# Arma el texto de la cita a partir de los metadatos de un pedazo.
# Recibe: el diccionario de metadatos.
# Devuelve: un texto como "manual_tienda.pdf, pág. 2".
def formatear_cita(metadato):
    return f"{metadato['archivo']}, pág. {metadato['pagina']}"

# Prueba del archivo: indexa si hace falta y hace una búsqueda de ejemplo.
if __name__ == "__main__":
    base = obtener_base()

    if contar_pedazos(base) == 0:
        print("La base está vacía. Indexando...")
        cantidad = indexar(base)
        print(f"Pedazos guardados: {cantidad}")

    print(f"\nPedazos en la base: {contar_pedazos(base)}")
    print(f"Archivos: {archivos_indexados(base)}")

    pregunta = "¿Desde qué monto el envío es gratis?"
    print(f"\nBuscando: {pregunta}")
    for documento, similitud in buscar(base, pregunta):
        print(f"  {similitud:.3f} | ({formatear_cita(documento.metadata)}) {documento.page_content[:80]}...")