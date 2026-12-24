""" Base de datos del registro de consultas (SQLAlchemy + SQLite) """

from datetime import datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from config import URL_BASE_DATOS

motor = create_engine(URL_BASE_DATOS)

# Clase base de la que heredan todos los modelos
class Base(DeclarativeBase):
    pass

# Una consulta hecha a la API: cada atributo es una columna de la tabla "consultas".
class Consulta(Base):
    __tablename__ = "consultas"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime]
    pregunta: Mapped[str]
    respuesta: Mapped[str]
    archivo: Mapped[str | None]
    cantidad_fuentes: Mapped[int]
    
Base.metadata.create_all(motor)

# Guarda una consulta en la base de datos, con la fecha y hora actual.
# Recibe: la pregunta, la respuesta, el archivo elegido (o None si fue en todos)
#         y la cantidad de fuentes citadas.
# Devuelve: el id que le asignó la base a la consulta guardada.
def guardar_consulta(pregunta, respuesta, archivo, cantidad_fuentes):
    with Session(motor) as sesion:
        consulta = Consulta(
            fecha=datetime.now(),
            pregunta=pregunta,
            respuesta=respuesta,
            archivo=archivo,
            cantidad_fuentes=cantidad_fuentes,
        )
        sesion.add(consulta)
        sesion.commit()
        return consulta.id
    
# Lee las últimas consultas guardadas, de la más nueva a la más vieja.
# Recibe: la cantidad máxima de consultas a devolver, y si hay que traer
#         solo las que no tuvieron fuentes (las que no encontró en los documentos).
# Devuelve: una lista de diccionarios con los datos de cada consulta
#           (vacía si no hay ninguna que cumpla).
def listar_consultas(limite, solo_sin_fuentes=False):
    with Session(motor) as sesion:
        consulta_sql = select(Consulta)
        if solo_sin_fuentes:
            consulta_sql = consulta_sql.where(Consulta.cantidad_fuentes == 0)
        consulta_sql = consulta_sql.order_by(Consulta.id.desc()).limit(limite)

        consultas = sesion.scalars(consulta_sql).all()

        resultado = []
        for consulta in consultas:
            resultado.append({
                "id": consulta.id,
                "fecha": consulta.fecha,
                "pregunta": consulta.pregunta,
                "respuesta": consulta.respuesta,
                "archivo": consulta.archivo,
                "cantidad_fuentes": consulta.cantidad_fuentes,
            })
    return resultado