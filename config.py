# ---------- Carpetas ----------
CARPETA_DOCUMENTOS = "documentos"   # donde van los PDFs
CARPETA_BASE = "chroma_db"          # donde ChromaDB guarda los pedazos
COLECCION = "documentos"            # nombre de la colección dentro de ChromaDB

# ---------- Chunking ----------
TAMANO_PEDAZO = 300                 # tamaño máximo de cada pedazo, en caracteres
SOLAPAMIENTO = 0                    # caracteres repetidos entre pedazos seguidos

# ---------- Búsqueda ----------
MODELO_EMBEDDINGS = "paraphrase-multilingual-MiniLM-L12-v2"
CANTIDAD_RESULTADOS = 3             # cuántos pedazos se le pasan a Claude
UMBRAL = 0.3                        # similitud mínima para considerar un pedazo

# ---------- Claude ----------
MODELO_CLAUDE = "claude-haiku-4-5"
MAX_TOKENS = 1000
MAX_MENSAJES = 10                   # mensajes del historial que se recuerdan

# ---------- Registro de consultas ----------
URL_BASE_DATOS = "sqlite:///consultas.db"   # base de datos donde se guarda cada consulta