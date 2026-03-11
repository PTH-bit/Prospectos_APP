import time
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import models
from datetime import datetime, date
from models import TipoUsuario
from models import EstadoProspecto
import random

# Setup a test database
engine = create_engine('sqlite:///:memory:')
models.Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
db = Session()

# Add test data
print("Adding data...")
for i in range(1, 101):
    user = models.Usuario(id=i, username=f"agent{i}", email=f"agent{i}@test.com", hashed_password="pw", tipo_usuario=TipoUsuario.AGENTE.value, activo=1)
    db.add(user)
db.commit()

# Populate some data
for i in range(1, 101): # 100 agents
    for j in range(100): # 100 prospects each = 10k total
        p = models.Prospecto(
            id=i*1000 + j,
            nombre=f"p_{i}_{j}",
            agente_asignado_id=i,
            fecha_registro=datetime(2023, 1, 15)
        )
        db.add(p)

        h = models.HistorialEstado(
            id=i*1000 + j,
            prospecto_id=p.id,
            usuario_id=i,
            estado_nuevo=EstadoProspecto.GANADO.value,
            fecha_cambio=datetime(2023, 1, 15)
        )
        db.add(h)

        c = models.EstadisticaCotizacion(
            id=i*1000 + j,
            agente_id=i,
            fecha_cotizacion=date(2023, 1, 15)
        )
        db.add(c)
db.commit()
print("Data added.")

fecha_inicio_dt = datetime(2023, 1, 1)
fecha_fin_dt = datetime(2023, 1, 31)
fecha_inicio_obj = date(2023, 1, 1)
fecha_fin_obj = date(2023, 1, 31)

def original_method():
    agentes_con_prospectos = db.query(
        models.Usuario.id,
        models.Usuario.username
    ).filter(
        models.Usuario.tipo_usuario == TipoUsuario.AGENTE.value,
        models.Usuario.activo == 1
    ).all()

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
    return conversion_agentes

from sqlalchemy import func

def optimized_method():
    agentes_con_prospectos = db.query(
        models.Usuario.id,
        models.Usuario.username
    ).filter(
        models.Usuario.tipo_usuario == TipoUsuario.AGENTE.value,
        models.Usuario.activo == 1
    ).all()

    agentes_dict = {agente.id: {
        'id': agente.id,
        'username': agente.username,
        'total_prospectos': 0,
        'cotizados': 0,
        'ganados': 0
    } for agente in agentes_con_prospectos}

    if not agentes_dict:
        return []

    agentes_ids = list(agentes_dict.keys())

    # Total prospectos
    prospectos_counts = db.query(
        models.Prospecto.agente_asignado_id,
        func.count(models.Prospecto.id)
    ).filter(
        models.Prospecto.agente_asignado_id.in_(agentes_ids),
        models.Prospecto.fecha_registro >= fecha_inicio_dt,
        models.Prospecto.fecha_registro <= fecha_fin_dt
    ).group_by(models.Prospecto.agente_asignado_id).all()

    for agente_id, count in prospectos_counts:
        agentes_dict[agente_id]['total_prospectos'] = count

    # Ganados
    ganados_counts = db.query(
        models.HistorialEstado.usuario_id,
        func.count(models.HistorialEstado.id)
    ).filter(
        models.HistorialEstado.usuario_id.in_(agentes_ids),
        models.HistorialEstado.estado_nuevo == EstadoProspecto.GANADO.value,
        models.HistorialEstado.fecha_cambio >= fecha_inicio_dt,
        models.HistorialEstado.fecha_cambio <= fecha_fin_dt
    ).group_by(models.HistorialEstado.usuario_id).all()

    for agente_id, count in ganados_counts:
        agentes_dict[agente_id]['ganados'] = count

    # Cotizados
    cotizados_counts = db.query(
        models.EstadisticaCotizacion.agente_id,
        func.count(models.EstadisticaCotizacion.id)
    ).filter(
        models.EstadisticaCotizacion.agente_id.in_(agentes_ids),
        models.EstadisticaCotizacion.fecha_cotizacion >= fecha_inicio_obj,
        models.EstadisticaCotizacion.fecha_cotizacion <= fecha_fin_obj
    ).group_by(models.EstadisticaCotizacion.agente_id).all()

    for agente_id, count in cotizados_counts:
        agentes_dict[agente_id]['cotizados'] = count

    return list(agentes_dict.values())

# Warmup
r1 = original_method()
r2 = optimized_method()

# verify results are identical
def s(res):
    return sorted(res, key=lambda x: x['id'])

assert s(r1) == s(r2), "Results don't match!"

# Benchmark
import timeit
print("Original:", timeit.timeit(original_method, number=10))
print("Optimized:", timeit.timeit(optimized_method, number=10))
