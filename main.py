""" Interfaz """

from asistente import fuentes_citadas, responder
from base import archivos_indexados, contar_pedazos, formatear_cita, indexar, obtener_base

AYUDA = """Comandos:
  archivos         muestra los archivos indexados
  usar <archivo>   busca solo en ese archivo
  usar todos       vuelve a buscar en todos
  indexar          vuelve a cargar la carpeta de documentos
  nuevo            empieza una conversación nueva
  ayuda            muestra esta ayuda
  salir            termina
Cualquier otra cosa es una pregunta."""


# Muestra la respuesta del asistente y, abajo, solo las fuentes que citó.
# Recibe: el texto de la respuesta y los Documents que recibió Claude.
# No devuelve nada: solo imprime.
def mostrar_respuesta(texto, documentos):
    print(f"Asistente: {texto}")

    citadas = fuentes_citadas(texto, documentos)
    if citadas:
        print("\nFuentes:")
        for numero, metadato in citadas:
            print(f"  [{numero}] {formatear_cita(metadato)}")


# El programa: abre la base (indexando si está vacía) y atiende comandos y preguntas.
def main():
    print("Chateá con tus documentos\n")
    base = obtener_base()

    if contar_pedazos(base) == 0:
        print("La base está vacía. Indexando la carpeta de documentos...")
        cantidad = indexar(base)
        print(f"Listo: {cantidad} pedazos.\n")

    print(AYUDA)

    historial = []
    archivo = None  # None = buscar en todos

    while True:
        if archivo is None:
            donde = "todos"
        else:
            donde = archivo
        entrada = input(f"\nVos ({donde}): ").strip()

        # ---------- Comandos ----------
        if entrada == "":
            continue

        if entrada.lower() in ("salir", "chau", "exit"):
            print("¡Hasta luego!")
            break

        if entrada == "ayuda":
            print(AYUDA)
            continue

        if entrada == "archivos":
            for nombre in archivos_indexados(base):
                print(f"  - {nombre}")
            continue

        if entrada == "indexar":
            print("Indexando...")
            cantidad = indexar(base)
            print(f"Listo: {cantidad} pedazos.")
            archivo = None
            historial = []
            continue

        if entrada == "nuevo":
            historial = []
            print("Conversación nueva.")
            continue

        if entrada.startswith("usar "):
            nombre = entrada[5:].strip()
            if nombre == "todos":
                archivo = None
                historial = []
                print("Buscando en todos los archivos.")
            elif nombre in archivos_indexados(base):
                archivo = nombre
                historial = []
                print(f"Buscando solo en {nombre}.")
            else:
                print(f"'{nombre}' no está indexado. Escribí 'archivos' para ver cuáles hay.")
            continue

        # ---------- Pregunta ----------
        try:
            texto, documentos, pregunta_busqueda = responder(base, historial, entrada, archivo)
            mostrar_respuesta(texto, documentos)
        except Exception as e:
            print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()