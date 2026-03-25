import time
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import models
from models import Base
from main import EstadoProspecto, TipoUsuario, check_inactivity

# Configure in-memory SQLite for benchmark
engine = create_engine('sqlite:///:memory:', echo=False)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)

db = SessionLocal()

# Populate data
print("Populating data...")
# Add some admins
for i in range(5):
    admin = models.Usuario(
        username=f"admin{i}",
        email=f"admin{i}@test.com",
        hashed_password="hash",
        tipo_usuario=TipoUsuario.ADMINISTRADOR.value,
        activo=1
    )
    db.add(admin)

# Add some agents
for i in range(10):
    agent = models.Usuario(
        username=f"agent{i}",
        email=f"agent{i}@test.com",
        hashed_password="hash",
        tipo_usuario=TipoUsuario.AGENTE.value,
        activo=1
    )
    db.add(agent)

db.commit()

# Add a large number of inactive prospectos
limite = datetime.now() - timedelta(hours=5)

for i in range(2000):
    p = models.Prospecto(
        nombre=f"Prospecto{i}",
        apellido="Test",
        estado=EstadoProspecto.NUEVO.value,
        fecha_registro=limite,
        agente_asignado_id=None if i % 2 == 0 else (i % 10) + 6 # Half unassigned, half assigned to agents
    )
    db.add(p)

db.commit()

# Also add some notifications to simulate existing alerts
for i in range(500):
    n = models.Notificacion(
        usuario_id=1,
        prospecto_id=i+1,
        tipo="inactividad",
        mensaje="Alerta previa",
        fecha_creacion=datetime.now() - timedelta(hours=2)
    )
    db.add(n)

db.commit()

print("Running benchmark...")
start_time = time.time()
count = check_inactivity(db)
end_time = time.time()

print(f"Time taken: {end_time - start_time:.4f} seconds")
print(f"Notifications created: {count}")
