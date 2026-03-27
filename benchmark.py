import time
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Prospecto, EstadisticaCotizacion, Documento

# Setup in-memory SQLite
engine = create_engine('sqlite:///:memory:', connect_args={"check_same_thread": False})
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

# Create dummy data
for i in range(1000):
    p = Prospecto(nombre=f"Prospecto {i}")
    db.add(p)
db.commit()

now = datetime.now()
for i in range(1000):
    e = EstadisticaCotizacion(id_cotizacion=f"COT-{i}", prospecto_id=i+1, fecha_cotizacion=now)
    db.add(e)
    d = Documento(id_documento=f"DOC-{i}", prospecto_id=i+1, nombre_archivo=f"file_{i}.pdf", tipo_documento="pdf", ruta_archivo=f"/files/{i}.pdf")
    db.add(d)
db.commit()

def test_original_cotizacion(valor_id):
    estadisticas = db.query(EstadisticaCotizacion).filter(
        EstadisticaCotizacion.id_cotizacion.ilike(f"%{valor_id}%")
    ).all()
    resultados = []
    for stats in estadisticas:
        prospecto = db.query(Prospecto).filter(
            Prospecto.id == stats.prospecto_id
        ).first()
        if prospecto:
            resultados.append(prospecto)
    return len(resultados)

def test_optimized_cotizacion(valor_id):
    resultados = db.query(Prospecto).join(
        EstadisticaCotizacion,
        Prospecto.id == EstadisticaCotizacion.prospecto_id
    ).filter(
        EstadisticaCotizacion.id_cotizacion.ilike(f"%{valor_id}%")
    ).all()
    return len(resultados)

def test_original_documento(valor_id):
    documentos = db.query(Documento).filter(
        Documento.id_documento.ilike(f"%{valor_id}%")
    ).all()
    resultados = []
    for doc in documentos:
        prospecto = db.query(Prospecto).filter(
            Prospecto.id == doc.prospecto_id
        ).first()
        if prospecto:
            resultados.append(prospecto)
    return len(resultados)

def test_optimized_documento(valor_id):
    resultados = db.query(Prospecto).join(
        Documento,
        Prospecto.id == Documento.prospecto_id
    ).filter(
        Documento.id_documento.ilike(f"%{valor_id}%")
    ).all()
    return len(resultados)


print("Running baseline (Cotizacion)...")
start = time.time()
for _ in range(100):
    test_original_cotizacion("COT")
end = time.time()
print(f"Original took: {end - start:.4f} seconds")

print("Running optimized (Cotizacion)...")
start = time.time()
for _ in range(100):
    test_optimized_cotizacion("COT")
end = time.time()
print(f"Optimized took: {end - start:.4f} seconds")

print("Running baseline (Documento)...")
start = time.time()
for _ in range(100):
    test_original_documento("DOC")
end = time.time()
print(f"Original took: {end - start:.4f} seconds")

print("Running optimized (Documento)...")
start = time.time()
for _ in range(100):
    test_optimized_documento("DOC")
end = time.time()
print(f"Optimized took: {end - start:.4f} seconds")
