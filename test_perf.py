import time
import asyncio
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from database import Base, engine as default_engine
import models
from datetime import datetime, timedelta
import main

# Use in-memory sqlite for testing
engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# To count queries
query_count = 0
@event.listens_for(engine, "before_cursor_execute")
def receive_before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    global query_count
    if not statement.startswith("SAVEPOINT") and not statement.startswith("RELEASE"):
        query_count += 1

def setup_db(db):
    # Create user
    user = models.Usuario(username="testuser", email="test@test.com", hashed_password="pwd", tipo_usuario="Agente", activo=1)
    db.add(user)
    db.commit()

    # Create prospectos and notificaciones
    now = datetime.now()
    for i in range(100):
        prospecto = models.Prospecto(nombre=f"Prospecto {i}", apellido="P", telefono="123", estado="NUEVO")
        db.add(prospecto)
        db.flush() # get id

        notificacion = models.Notificacion(
            mensaje=f"Notificacion {i}",
            tipo="ALERTA",
            usuario_id=user.id,
            prospecto_id=prospecto.id,
            fecha_programada=now - timedelta(days=1),
            leida=False
        )
        db.add(notificacion)

    db.commit()
    return user

class MockRequest:
    def __init__(self, user):
        self.user = user
        self.session = {}

async def mock_get_current_user(request, db):
    return request.user

# override dependency
main.get_current_user = mock_get_current_user

async def run_bench():
    global query_count
    db = SessionLocal()
    user = setup_db(db)
    request = MockRequest(user)

    query_count = 0
    start = time.perf_counter()

    response = await main.obtener_notificaciones_pendientes(request, db)

    end = time.perf_counter()
    duration = end - start

    print(f"Time taken: {duration:.4f} seconds")
    print(f"Queries executed: {query_count}")

    # parse response
    import json
    res = json.loads(response.body.decode())
    print(f"Notifications returned: {len(res['notificaciones'])}")

    db.close()

if __name__ == "__main__":
    asyncio.run(run_bench())
