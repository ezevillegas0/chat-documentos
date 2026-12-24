""" Tests de db.py contra una base de datos temporal (no tocan consultas.db) """

from sqlalchemy import create_engine

import db


# Guardar dos consultas y leerlas: tienen que volver de la más nueva a la más vieja,
# y el filtro tiene que dejar solo la que no tuvo fuentes.
def test_guardar_y_listar_consultas(monkeypatch, tmp_path):
    motor_prueba = create_engine(f"sqlite:///{tmp_path / 'prueba.db'}")
    db.Base.metadata.create_all(motor_prueba)
    monkeypatch.setattr(db, "motor", motor_prueba)

    primera = db.guardar_consulta("¿Hacen envíos?", "Sí [1].", None, 1)
    segunda = db.guardar_consulta("¿Venden autos?", "No encontré esa información.", "manual_tienda.pdf", 0)

    todas = db.listar_consultas(10)
    sin_fuentes = db.listar_consultas(10, solo_sin_fuentes=True)

    assert [consulta["id"] for consulta in todas] == [segunda, primera]
    assert len(sin_fuentes) == 1
    assert sin_fuentes[0]["pregunta"] == "¿Venden autos?"
    assert sin_fuentes[0]["archivo"] == "manual_tienda.pdf"