""" Pasar de PDFs a pedazos """

import os

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from config import CARPETA_DOCUMENTOS, SOLAPAMIENTO, TAMANO_PEDAZO

# Limpia el texto extraído de un PDF: cambia los saltos de línea por espacios y deja un solo espacio entre palabras.
def limpiar(texto):
    sin_saltos = texto.replace("\n", " ")
    return " ".join(sin_saltos.split())

# Lee un PDF y lo convierte en una lista de Documents, uno por página.
# Devuelve: una lista de Documents con el texto limpio de cada página, y el
#           nombre del archivo y el número de página en los metadatos.
def cargar_pdf(ruta):
    nombre_archivo = os.path.basename(ruta)
    lector = PdfReader(ruta)

    documentos = []
    for numero, pagina in enumerate(lector.pages, start=1):
        texto = limpiar(pagina.extract_text())
        if texto == "":
            continue

        documento = Document(
            page_content=texto,
            metadata={"archivo": nombre_archivo, "pagina": numero},
        )
        documentos.append(documento)
    return documentos

# Parte una lista de Documents en pedazos más chicos, respetando las oraciones.
# Cada pedazo conserva los metadatos de su página.
# Devuelve: una lista de Documents más chicos, del tamaño definido en config.py.
def partir(documentos):
    divisor = RecursiveCharacterTextSplitter(
        chunk_size=TAMANO_PEDAZO,
        chunk_overlap=SOLAPAMIENTO,
        separators=[". ", " ", ""],
        keep_separator="end",
    )
    return divisor.split_documents(documentos)

# Busca los PDFs de una carpeta.
def listar_pdfs(carpeta=CARPETA_DOCUMENTOS):
    rutas = []
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.lower().endswith(".pdf"):
            rutas.append(os.path.join(carpeta, nombre))
    return rutas

# Carga y parte todos los PDFs de una carpeta.
# Devuelve: una sola lista con los pedazos de todos los PDFs.
def cargar_carpeta(carpeta=CARPETA_DOCUMENTOS):
    todos_los_pedazos = []
    for ruta in listar_pdfs(carpeta):
        documentos = cargar_pdf(ruta)
        pedazos = partir(documentos)
        todos_los_pedazos.extend(pedazos)
    return todos_los_pedazos

# Prueba del archivo: muestra cuántas páginas y pedazos salen de cada PDF.
if __name__ == "__main__":
    rutas = listar_pdfs()
    print(f"PDFs encontrados: {len(rutas)}")

    for ruta in rutas:
        documentos = cargar_pdf(ruta)
        pedazos = partir(documentos)
        print(f"  {os.path.basename(ruta)}: {len(documentos)} páginas con texto, {len(pedazos)} pedazos")

    todos = cargar_carpeta()
    print(f"\nTotal: {len(todos)} pedazos")
    print(f"\nEjemplo:\n  {todos[1].metadata}\n  {todos[1].page_content}")