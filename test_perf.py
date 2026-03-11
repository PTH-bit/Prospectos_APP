import time
import os
import sys
from datetime import datetime, timedelta

# Mock database setup to test performance
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy import create_engine

# Using SQLite for the test
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

from sqlalchemy.orm import sessionmaker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Need to load models
import models
from models import Prospecto, Notificacion, Usuario, TipoUsuario, EstadoProspecto

def create_mock_data(db: Session, n_prospectos=1000):
    # Clear existing
    db.query(Notificacion).delete()
    db.query(Prospecto).delete()
    db.query(Usuario).delete()

    # Create admin
    admin = Usuario(
        username="admin1",
        email="admin@test.com",
        hashed_password="123",
        tipo_usuario=TipoUsuario.ADMINISTRADOR.value,
        activo=1
    )
    db.add(admin)

    # Create agent
    agent = Usuario(
        username="agent1",
        email="agent@test.com",
        hashed_password="123",
        tipo_usuario=TipoUsuario.AGENTE.value,
        activo=1
    )
    db.add(agent)
    db.commit()

    limite = datetime.now() - timedelta(hours=5)

    prospectos = []
    for i in range(n_prospectos):
        p = Prospecto(
            nombre=f"Prospecto {i}",
            telefono="123456789",
            estado=EstadoProspecto.NUEVO.value,
            fecha_registro=limite,
            agente_asignado_id=agent.id if i % 2 == 0 else None
        )
        prospectos.append(p)

    db.bulk_save_objects(prospectos)
    db.commit()

    # Add notifications for half of them
    prospectos_db = db.query(Prospecto).all()
    notifs = []
    for i in range(len(prospectos_db) // 2):
        n = Notificacion(
            usuario_id=admin.id,
            prospecto_id=prospectos_db[i].id,
            tipo="inactividad",
            mensaje="Test",
            fecha_creacion=datetime.now() - timedelta(hours=12)
        )
        notifs.append(n)

    db.bulk_save_objects(notifs)
    db.commit()

# Need to patch main.py check_inactivity slightly because it uses database which imports postgres env
import main

def run_test():
    models.Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        print("Creating mock data...")
        create_mock_data(db, 2000)

        print("Running original function...")
        start = time.time()
        count = main.check_inactivity(db)
        end = time.time()

        print(f"Generated {count} alerts in {end - start:.4f} seconds.")
    finally:
        db.close()

if __name__ == "__main__":
    run_test()
