""" Chat de consola que le pregunta a la API (un cliente de verdad) """

import os

import requests
from dotenv import load_dotenv

load_dotenv()
URL_API = "http://127.0.0.1:8000"
HEADERS = {"X-API-Key": os.getenv("CLAVE_API")}


# Le pide a la API la lista de archivos indexados.
# Recibe: nada.
# Devuelve: la lista de nombres de archivo,
#           o None si no se pudo conectar o la API respondió con un error.
def pedir_archivos():
    try:
        respuesta = requests.get(f"{URL_API}/archivos", headers=HEADERS)
    except requests.exceptions.ConnectionError:
        print("❌ No se pudo conectar con la API. ¿Está levantada?")
        return None

    if respuesta.status_code != 200:
        print(f"❌ Error {respuesta.status_code}: {respuesta.text}")
        return None

    datos = respuesta.json()
    return datos["archivos"]


# Sube un PDF a la API para que lo indexe.
# Recibe: la ruta del PDF en esta computadora.
# Devuelve: el diccionario de la respuesta (archivos y cantidad de pedazos),
#           o None si el archivo no existe, no se pudo conectar o la API respondió con un error.
def subir_pdf(ruta):
    if not os.path.exists(ruta):
        print(f"❌ No existe el archivo {ruta}")
        return None

    try:
        with open(ruta, "rb") as pdf:
            respuesta = requests.post(f"{URL_API}/indexar", headers=HEADERS, files={"archivo": pdf})
    except requests.exceptions.ConnectionError:
        print("❌ No se pudo conectar con la API. ¿Está levantada?")
        return None

    if respuesta.status_code != 200:
        print(f"❌ Error {respuesta.status_code}: {respuesta.text}")
        return None

    return respuesta.json()


# Le manda una pregunta a la API, junto con el historial y el archivo elegido.
# Recibe: la pregunta (texto), el historial (lista de diccionarios) y el archivo
#         (texto, o None para buscar en todos).
# Devuelve: el diccionario de la respuesta (respuesta, fuentes e historial),
#           o None si no se pudo conectar o la API respondió con un error.
def preguntar_api(pregunta, historial, archivo):
    cuerpo = {"pregunta": pregunta, "historial": historial, "archivo": archivo}
    try:
        respuesta = requests.post(f"{URL_API}/preguntar", headers=HEADERS, json=cuerpo)
    except requests.exceptions.ConnectionError:
        print("❌ No se pudo conectar con la API. ¿Está levantada?")
        return None

    if respuesta.status_code != 200:
        print(f"❌ Error {respuesta.status_code}: {respuesta.text}")
        return None

    return respuesta.json()


# Muestra la respuesta de la API y, abajo, las fuentes citadas.
# Recibe: el diccionario que devolvió la API.
# No devuelve nada: solo imprime.
def mostrar_respuesta(datos):
    print(f"Asistente: {datos['respuesta']}")

    if datos["fuentes"]:
        print("\nFuentes:")
        for fuente in datos["fuentes"]:
            print(f"  [{fuente['numero']}] {fuente['archivo']}, pág. {fuente['pagina']}")


# El chat: lee preguntas y comandos, habla con la API y guarda el historial que vuelve.
def main():
    print("Chat con la API ('archivos', 'subir <ruta>', 'usar <archivo>', 'usar todos', 'nuevo', 'salir')")
    historial = []
    archivo = None  # None = buscar en todos

    while True:
        if archivo is None:
            donde = "todos"
        else:
            donde = archivo
        entrada = input(f"\nVos ({donde}): ").strip()

        if entrada == "":
            continue

        if entrada == "salir":
            print("¡Hasta luego!")
            break

        if entrada == "nuevo":
            historial = []
            print("Conversación nueva.")
            continue

        if entrada == "archivos":
            nombres = pedir_archivos()
            if nombres is not None:
                print("Archivos indexados:")
                for nombre in nombres:
                    print(f"  - {nombre}")
            continue

        if entrada.startswith("subir "):
            ruta = entrada[6:].strip()
            print("Subiendo e indexando (puede tardar)...")
            datos = subir_pdf(ruta)
            if datos is not None:
                print(f"Listo. Archivos: {datos['archivos']} ({datos['cantidad_pedazos']} pedazos)")
            continue

        if entrada.startswith("usar "):
            nombre = entrada[5:].strip()
            if nombre == "todos":
                archivo = None
                historial = []
                print("Buscando en: todos. Conversación nueva.")
                continue

            nombres = pedir_archivos()
            if nombres is None:
                continue
            if nombre not in nombres:
                print(f"❌ {nombre} no está indexado. Usá 'archivos' para ver cuáles hay.")
                continue

            archivo = nombre
            historial = []
            print(f"Buscando en: {nombre}. Conversación nueva.")
            continue

        datos = preguntar_api(entrada, historial, archivo)
        if datos is None:
            continue

        mostrar_respuesta(datos)
        historial = datos["historial"]
        print(f"(historial: {len(historial)} mensajes)")


if __name__ == "__main__":
    main()