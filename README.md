# Chateá con tus documentos

Asistente de consola que responde preguntas sobre tus PDFs usando **RAG** (Retrieval-Augmented Generation): busca los fragmentos relevantes de tus documentos y Claude responde **solo con esa información, citando el archivo y la página** de cada dato.

```
Vos (todos): ¿Desde qué monto el envío es gratis?
Asistente: El envío es gratis en compras superiores a 80000 pesos [1].

Fuentes:
  [1] manual_tienda.pdf, pág. 1

Vos (todos): ¿Y si compro menos?
Asistente: El costo se calcula según el código postal y se muestra antes de finalizar la compra [1].
```

## Características

- Responde solo con la información de los documentos; si no está, lo dice en vez de inventar.
- Cita el archivo y la página de cada dato.
- Recuerda la conversación y entiende preguntas de seguimiento (reformula la pregunta antes de buscar).
- Búsqueda semántica: encuentra la respuesta aunque la pregunta use otras palabras que el documento.
- Permite buscar en todos los PDFs o en uno solo.
- Incluye un set de evaluación que mide la búsqueda y las respuestas por separado.

## Cómo funciona

```
PREPARAR (una vez)
PDFs -> texto por página -> pedazos por oraciones -> embeddings -> ChromaDB

PREGUNTAR (cada vez)
pregunta -> reformular con el historial -> buscar los pedazos más parecidos
         -> Claude responde con esos pedazos -> respuesta + fuentes citadas
```

## Tecnologías

- **Python**
- **LangChain**: documentos, chunking, vector store y cadenas
- **ChromaDB**: base de datos vectorial local
- **sentence-transformers**: embeddings con un modelo multilingüe local (`paraphrase-multilingual-MiniLM-L12-v2`)
- **Claude (Anthropic API)**: generación de respuestas y reformulación de preguntas
- **pypdf**: extracción de texto de PDFs

## Instalación

```bash
git clone https://github.com/<tu-usuario>/chat-documentos.git
cd chat-documentos
python -m venv venv
venv\Scripts\activate        # en Windows
pip install -r requirements.txt
```

Creá un archivo `.env` a partir de `.env.example` con tu API key de Anthropic.

## Uso

Poné tus PDFs en la carpeta `documentos/` (el repo incluye `manual_tienda.pdf` como ejemplo) y ejecutá:

```bash
python main.py
```

La primera vez indexa los documentos automáticamente.

| Comando | Qué hace |
|---|---|
| `archivos` | muestra los archivos indexados |
| `usar <archivo>` | busca solo en ese archivo |
| `usar todos` | vuelve a buscar en todos |
| `indexar` | vuelve a cargar la carpeta de documentos |
| `nuevo` | empieza una conversación nueva |
| `salir` | termina |

## Evaluación

`evaluar.py` toma un examen de <N> casos de prueba (preguntas directas, parafraseadas, que requieren deducción y fuera de los documentos) y mide:

- **Búsqueda**: si el fragmento con la respuesta está entre los resultados (*hit rate @ k*).
- **Respuestas**: si la respuesta es correcta, usando a Claude como corrector (*LLM as a judge*).

| Configuración | Búsqueda | Respuestas |
|---|---|---|
| <tus resultados> | | |

Configuración elegida: <la que elegiste y por qué, en una línea>.

## Decisiones de diseño

- **Chunking por oraciones**: los fragmentos se leen completos y se pueden mostrar como cita.
- **Respuesta acotada a los documentos**: reglas en el system prompt y, si la búsqueda no encuentra nada, se responde sin llamar al modelo.
- **Reformulación de preguntas**: la búsqueda no ve la conversación, así que las preguntas de seguimiento se reescriben antes de buscar.
- **Historial sin documentos**: solo el mensaje actual lleva los fragmentos, para que los tokens no crezcan con la conversación.
- **Lectura de PDF con pypdf**: el loader de LangChain está en `langchain-community`, que se está discontinuando.

## Limitaciones y próximos pasos

- No lee PDFs escaneados (necesitaría OCR).
- Reindexar reconstruye toda la base; con muchos documentos convendría indexar solo los que cambiaron.
- Interfaz de consola: el siguiente paso es exponerlo como API con FastAPI y desplegarlo.

## Estructura

```
config.py      configuración (tamaño de pedazos, umbral, modelo)
cargar.py      PDF -> pedazos
base.py        ChromaDB: indexar y buscar
asistente.py   RAG: reformular, responder, memoria
main.py        chat por consola
evaluar.py     evaluación de búsqueda y respuestas
```