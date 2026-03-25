import time
import os
import random
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Date, ForeignKey
from sqlalchemy.orm import declarative_base, Session
from models import Usuario, Prospecto, Base

# Create SQLite database in memory
engine = create_engine('sqlite:///:memory:', echo=False)
Base.metadata.create_all(engine)

session = Session(engine)

# Create dummy users
servicio_cliente = Usuario(username="servicio_cliente", email="sc@example.com", hashed_password="123", tipo_usuario="agente", activo=1)
nuevo_usuario = Usuario(username="nuevo_inactivo", email="inactivo@example.com", hashed_password="123", tipo_usuario="agente", activo=0)
session.add_all([servicio_cliente, nuevo_usuario])
session.commit()

# Create dummy prospects assigned to the inactive user
prospectos = []
for i in range(10000):
    p = Prospecto(
        telefono=f"555{i:04d}",
        agente_asignado_id=nuevo_usuario.id,
        estado=random.choice(['nuevo', 'en_seguimiento', 'cotizado']),
        id_cliente=f"CL-{i}",
        id_solicitud=f"SOL-{i}"
    )
    prospectos.append(p)

session.add_all(prospectos)
session.commit()

print(f"Created {len(prospectos)} prospects assigned to the inactive user.")

# Baseline Approach (Loop)
start_time = time.time()
prospectos_activos = session.query(Prospecto).filter(
    Prospecto.agente_asignado_id == nuevo_usuario.id,
    Prospecto.estado.in_(['nuevo', 'en_seguimiento', 'cotizado'])
).all()

for prospecto in prospectos_activos:
    prospecto.agente_original_id = nuevo_usuario.id
    prospecto.agente_asignado_id = servicio_cliente.id

session.commit()
end_time = time.time()
baseline_time = end_time - start_time
print(f"Baseline (Loop) time: {baseline_time:.4f} seconds")

# Reset data
for prospecto in prospectos_activos:
    prospecto.agente_asignado_id = nuevo_usuario.id
    prospecto.agente_original_id = None
session.commit()

# Optimized Approach (Bulk Update)
start_time = time.time()
session.query(Prospecto).filter(
    Prospecto.agente_asignado_id == nuevo_usuario.id,
    Prospecto.estado.in_(['nuevo', 'en_seguimiento', 'cotizado'])
).update({
    Prospecto.agente_original_id: Prospecto.agente_asignado_id,
    Prospecto.agente_asignado_id: servicio_cliente.id
}, synchronize_session=False)

session.commit()
end_time = time.time()
optimized_time = end_time - start_time
print(f"Optimized (Bulk Update) time: {optimized_time:.4f} seconds")
print(f"Improvement: {baseline_time / optimized_time:.2f}x faster")
