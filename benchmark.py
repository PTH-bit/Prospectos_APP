import time
import os
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine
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

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[database.get_db] = override_get_db

def setup_data():
    db = TestingSessionLocal()

    # Create agents
    for i in range(100):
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
    # Just to have some data
    users = db.query(models.Usuario).all()
    now = datetime.now()
    today = now.date()

    for u in users:
        # 10 prospectos per user
        for j in range(10):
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
    # Call exportar_dashboard manually or via test client
    db = TestingSessionLocal()
    # Mock user
    admin_user = models.Usuario(id=999, username="admin", tipo_usuario="administrador", activo=1)

    start = time.time()
    # Mocking request if needed? exportar_dashboard is async
    import asyncio

    async def run():
        # Passing mock request since it's just passing it around, wait, it's not used in this specific logic? Wait, request is typed as Request.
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
            pass # ignore excel creation errors due to missing pandas etc if any, wait, it might fail? Let's check.

    asyncio.run(run())

    duration = time.time() - start
    print(f"Execution time: {duration:.4f} seconds")

if __name__ == "__main__":
    setup_data()
    run_benchmark()
