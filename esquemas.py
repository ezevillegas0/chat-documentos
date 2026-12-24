""" Modelos de Pydantic: la forma de lo que entra y sale de la API """

from typing import Literal
from pydantic import BaseModel, Field
from config import MAX_MENSAJES

from datetime import datetime
from typing import Literal

# Un mensaje de la conversación, con el mismo formato que usa asistente.py.
class Mensaje(BaseModel):
    role: Literal["user", "assistant"]
    content: str


# Lo que manda el cliente para preguntar (entrada).
# El historial es opcional: si no se manda, la conversación arranca de cero.
# El archivo es opcional: si no se manda (None), se busca en todos.
class Pregunta(BaseModel):
    pregunta: str = Field(min_length=1)
    historial: list[Mensaje] = Field(default=[], max_length=MAX_MENSAJES)
    archivo: str | None = None


# Una fuente citada en la respuesta.
class Fuente(BaseModel):
    numero: int
    archivo: str
    pagina: int
    texto: str


# Lo que devuelve la API al responder (salida).
# Incluye el historial actualizado, para que el cliente lo mande en la próxima pregunta.
class Respuesta(BaseModel):
    respuesta: str
    fuentes: list[Fuente]
    historial: list[Mensaje]
    
# Lo que devuelve la API al listar los archivos (salida).
class Archivos(BaseModel):
    archivos: list[str]
    cantidad_pedazos: int
    
# Una consulta guardada en el registro.
class ConsultaGuardada(BaseModel):
    id: int
    fecha: datetime
    pregunta: str
    respuesta: str
    archivo: str | None
    cantidad_fuentes: int

# Lo que devuelve la API al listar el registro de consultas (salida).
class Consultas(BaseModel):
    consultas: list[ConsultaGuardada]