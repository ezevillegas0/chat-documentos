""" Tests de las funciones simples del proyecto (no usan Claude ni la base) """

from langchain_core.documents import Document

from asistente import fuentes_citadas
from base import formatear_cita
from cargar import limpiar


# limpiar() tiene que cambiar los saltos de línea por espacios.
def test_limpiar_saca_saltos_de_linea():
    resultado = limpiar("hola\nmundo")
    assert resultado == "hola mundo"


# limpiar() tiene que dejar un solo espacio entre palabras y sacar los de los bordes.
def test_limpiar_deja_un_solo_espacio():
    resultado = limpiar("  muchos    espacios   ")
    assert resultado == "muchos espacios"


# formatear_cita() tiene que armar el texto "archivo, pág. N".
def test_formatear_cita():
    metadato = {"archivo": "manual_tienda.pdf", "pagina": 2}
    resultado = formatear_cita(metadato)
    assert resultado == "manual_tienda.pdf, pág. 2"


# fuentes_citadas() tiene que devolver solo los documentos que aparecen citados en el texto.
def test_fuentes_citadas_solo_las_citadas():
    documentos = [
        Document(page_content="uno", metadata={"archivo": "a.pdf", "pagina": 1}),
        Document(page_content="dos", metadata={"archivo": "a.pdf", "pagina": 2}),
        Document(page_content="tres", metadata={"archivo": "b.pdf", "pagina": 5}),
    ]
    texto = "El envío es gratis [1] y tarda 3 días [3]."

    resultado = fuentes_citadas(texto, documentos)

    assert resultado == [
        (1, {"archivo": "a.pdf", "pagina": 1}),
        (3, {"archivo": "b.pdf", "pagina": 5}),
    ]


# fuentes_citadas() tiene que devolver una lista vacía si el texto no cita nada.
def test_fuentes_citadas_sin_citas():
    documentos = [Document(page_content="uno", metadata={"archivo": "a.pdf", "pagina": 1})]
    resultado = fuentes_citadas("No encontré esa información en los documentos.", documentos)
    assert resultado == []