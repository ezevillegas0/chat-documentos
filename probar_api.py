""" Chat de consola que le pregunta a la API (un cliente de verdad) """

import requests

URL = "http://127.0.0.1:8000/preguntar"


# Le manda una pregunta a la API, junto con el historial y el archivo elegido.
# Recibe: la pregunta (texto), el historial (lista de diccionarios) y el archivo
#         (texto, o None para buscar en todos).
# Devuelve: el diccionario de la respuesta (respuesta, fuentes e historial),
#           o None si no se pudo conectar o la API respondió con un error.
def preguntar_api(pregunta, historial, archivo):
    cuerpo = {"pregunta": pregunta, "historial": historial, "archivo": archivo}
    try:
        respuesta = requests.post(URL, json=cuerpo)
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


# El chat: lee preguntas y comandos, le pregunta a la API y guarda el historial que vuelve.
def main():
    print("Chat con la API ('usar <archivo>', 'usar todos', 'nuevo', 'salir')")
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

        if entrada.startswith("usar "):
            nombre = entrada[5:].strip()
            if nombre == "todos":
                archivo = None
            else:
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