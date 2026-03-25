import time
import os
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
import models
import database
from main import app, exportar_dashboard
from fastapi.testclient import TestClient

# Use in-memory sqlite
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

models.Base.metadata.create_all(bind=engine)

def setup_data():
    db = TestingSessionLocal()

    # Create agents
    for i in range(1000):
        user = models.Usuario(
            username=f"agente_{i}",
            email=f"agente_{i}@test.com",
            hashed_password="test",
            tipo_usuario="agente",
            activo=1
        )
        db.add(user)
    db.commit()

    # Create prospectos, historial, estadistica
    users = db.query(models.Usuario).all()
    now = datetime.now()
    today = now.date()

    for u in users:
        # 2 prospectos per user
        for j in range(2):
            p = models.Prospecto(
                nombre=f"Prospecto_{u.id}_{j}",
                telefono=f"123456789",
                agente_asignado_id=u.id,
                fecha_registro=now,
                estado="ganado"
            )
            db.add(p)
            db.flush()

            h = models.HistorialEstado(
                prospecto_id=p.id,
                usuario_id=u.id,
                estado_nuevo="ganado",
                fecha_cambio=now
            )
            db.add(h)

            e = models.EstadisticaCotizacion(
                prospecto_id=p.id,
                agente_id=u.id,
                fecha_cotizacion=today
            )
            db.add(e)

    db.commit()
    db.close()

def run_benchmark():
    db = TestingSessionLocal()
    admin_user = models.Usuario(id=9999, username="admin", tipo_usuario="administrador", activo=1)

    start = time.time()
    import asyncio

    async def run():
        from fastapi import Request
        request = Request({"type": "http"})
        try:
            res = await exportar_dashboard(
                request=request,
                periodo="mes",
                fecha_inicio=None,
                fecha_fin=None,
                db=db,
                user=admin_user
            )
        except Exception as e:
            pass

    asyncio.run(run())

    duration = time.time() - start
    print(f"Execution time (N=1000 agents): {duration:.4f} seconds")

if __name__ == "__main__":
    setup_data()
    run_benchmark()
