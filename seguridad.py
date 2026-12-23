""" Seguridad de la API: la clave para poder usarla """

import logging
import os
import secrets

from dotenv import load_dotenv
from fastapi import Header, HTTPException

logger = logging.getLogger(__name__)

load_dotenv()
CLAVE_API = os.getenv("CLAVE_API", "")

if not CLAVE_API:
    raise RuntimeError("Falta CLAVE_API en el archivo .env")

# Revisa que el pedido traiga la clave correcta en el header X-API-Key.
# Recibe: el valor del header (None si el cliente no lo mandó).
# No devuelve nada: si la clave falta o es incorrecta, responde 401
#                   y el endpoint no llega a ejecutarse.
def verificar_clave(x_api_key: str | None = Header(default=None)):
    if x_api_key is None or not secrets.compare_digest(x_api_key, CLAVE_API):
        logger.warning("Pedido rechazado: clave inválida o faltante")
        raise HTTPException(status_code=401, detail="Clave inválida o faltante")
        
