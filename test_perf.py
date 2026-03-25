import sys
import time
from datetime import datetime, date

# Create an in-memory SQLite database
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import models

engine = create_engine('sqlite:///:memory:')
models.Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
db = Session()

# Insert dummy data
from auth import get_password_hash
from models import TipoUsuario, EstadoProspecto

for i in range(100):
    user = models.Usuario(
        username=f"agente{i}",
        email=f"agente{i}@test.com",
        hashed_password=get_password_hash("test"),
        tipo_usuario=TipoUsuario.AGENTE.value,
        activo=1
    )
    db.add(user)
db.commit()

for i in range(1000):
    prospecto = models.Prospecto(
        agente_asignado_id=(i % 100) + 1,
        fecha_registro=datetime(2023, 1, 15),
        estado=EstadoProspecto.NUEVO.value
    )
    db.add(prospecto)

    historial = models.HistorialEstado(
        usuario_id=(i % 100) + 1,
        estado_nuevo=EstadoProspecto.GANADO.value,
        fecha_cambio=datetime(2023, 1, 15),
        prospecto_id=i+1
    )
    db.add(historial)

    cotizacion = models.EstadisticaCotizacion(
        agente_id=(i % 100) + 1,
        prospecto_id=i+1,
        fecha_cotizacion=date(2023, 1, 15)
    )
    db.add(cotizacion)
db.commit()

fecha_inicio_dt = datetime(2023, 1, 1)
fecha_fin_dt = datetime(2023, 1, 31)
fecha_inicio_obj = date(2023, 1, 1)
fecha_fin_obj = date(2023, 1, 31)

agentes_con_prospectos = db.query(
    models.Usuario.id,
    models.Usuario.username
).filter(
    models.Usuario.tipo_usuario == TipoUsuario.AGENTE.value,
    models.Usuario.activo == 1
).all()

# Measure current code
start_time = time.time()

conversion_agentes = []
for agente in agentes_con_prospectos:
    total_agente = db.query(models.Prospecto).filter(
        models.Prospecto.agente_asignado_id == agente.id,
        models.Prospecto.fecha_registro >= fecha_inicio_dt,
        models.Prospecto.fecha_registro <= fecha_fin_dt
    ).count()

    ganados_agente = db.query(models.HistorialEstado).filter(
        models.HistorialEstado.usuario_id == agente.id,
        models.HistorialEstado.estado_nuevo == EstadoProspecto.GANADO.value,
        models.HistorialEstado.fecha_cambio >= fecha_inicio_dt,
        models.HistorialEstado.fecha_cambio <= fecha_fin_dt
    ).count()

    cotizados_agente = db.query(models.EstadisticaCotizacion).filter(
        models.EstadisticaCotizacion.agente_id == agente.id,
        models.EstadisticaCotizacion.fecha_cotizacion >= fecha_inicio_obj,
        models.EstadisticaCotizacion.fecha_cotizacion <= fecha_fin_obj
    ).count()

    conversion_agentes.append({
        'id': agente.id,
        'username': agente.username,
        'total_prospectos': total_agente,
        'cotizados': cotizados_agente,
        'ganados': ganados_agente
    })

end_time = time.time()
print(f"Original logic took: {end_time - start_time:.4f} seconds")

# Optimized logic
from sqlalchemy import func

start_time = time.time()
conversion_agentes_opt = []

# Fetch all counts per agent in single queries
agente_ids = [agente.id for agente in agentes_con_prospectos]

# Total prospectos por agente
totales = dict(db.query(
    models.Prospecto.agente_asignado_id,
    func.count(models.Prospecto.id)
).filter(
    models.Prospecto.agente_asignado_id.in_(agente_ids),
    models.Prospecto.fecha_registro >= fecha_inicio_dt,
    models.Prospecto.fecha_registro <= fecha_fin_dt
).group_by(models.Prospecto.agente_asignado_id).all())

# Ganados por agente
ganados = dict(db.query(
    models.HistorialEstado.usuario_id,
    func.count(models.HistorialEstado.id)
).filter(
    models.HistorialEstado.usuario_id.in_(agente_ids),
    models.HistorialEstado.estado_nuevo == EstadoProspecto.GANADO.value,
    models.HistorialEstado.fecha_cambio >= fecha_inicio_dt,
    models.HistorialEstado.fecha_cambio <= fecha_fin_dt
).group_by(models.HistorialEstado.usuario_id).all())

# Cotizados por agente
cotizados = dict(db.query(
    models.EstadisticaCotizacion.agente_id,
    func.count(models.EstadisticaCotizacion.id)
).filter(
    models.EstadisticaCotizacion.agente_id.in_(agente_ids),
    models.EstadisticaCotizacion.fecha_cotizacion >= fecha_inicio_obj,
    models.EstadisticaCotizacion.fecha_cotizacion <= fecha_fin_obj
).group_by(models.EstadisticaCotizacion.agente_id).all())

for agente in agentes_con_prospectos:
    conversion_agentes_opt.append({
        'id': agente.id,
        'username': agente.username,
        'total_prospectos': totales.get(agente.id, 0),
        'cotizados': cotizados.get(agente.id, 0),
        'ganados': ganados.get(agente.id, 0)
    })

end_time = time.time()
print(f"Optimized logic took: {end_time - start_time:.4f} seconds")

# Verify both logics return the same results
assert conversion_agentes == conversion_agentes_opt, "Results do not match!"
print("Verification passed, results match!")
