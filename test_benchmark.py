import time
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import models
from models import Base
from datetime import datetime
import contextlib
import statistics

# Setup in-memory sqlite
engine = create_engine('sqlite:///:memory:', echo=False)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def seed_data(db):
    for i in range(100):
        prospecto = models.Prospecto(
            nombre=f"Prospecto {i}",
            fecha_registro=datetime.now(),
            estado="nuevo",
            telefono=f"55500{i:02d}",
            indicativo_telefono="57",
            cliente_recurrente=False,
            tiene_datos_completos=False
        )
        db.add(prospecto)
    db.commit()

    prospectos = db.query(models.Prospecto).all()

    for i, prospecto in enumerate(prospectos):
        for j in range(5):
            doc = models.Documento(
                prospecto_id=prospecto.id,
                id_documento=f"DOC-20230101-{i}-{j}",
                nombre_archivo=f"doc_{i}_{j}.pdf",
                tipo_documento="cotizacion",
                fecha_subida=datetime.now(), ruta_archivo="test.pdf"
            )
            db.add(doc)
    db.commit()

def run_query_original(db, valor_id):
    resultados = []
    documentos = db.query(models.Documento).filter(
        models.Documento.id_documento.ilike(f"%{valor_id}%")
    ).all()

    for doc in documentos:
        prospecto = db.query(models.Prospecto).filter(
            models.Prospecto.id == doc.prospecto_id
        ).first()
        if prospecto:
            resultados.append(prospecto)
    return resultados

def run_query_optimized(db, valor_id):
    resultados = []
    documentos = db.query(models.Documento).filter(
        models.Documento.id_documento.ilike(f"%{valor_id}%")
    ).all()

    if documentos:
        prospecto_ids = [doc.prospecto_id for doc in documentos]
        resultados = db.query(models.Prospecto).filter(
            models.Prospecto.id.in_(prospecto_ids)
        ).all()
    return resultados

def main():
    db = SessionLocal()
    seed_data(db)

    valor_id = "DOC"

    print("Benchmarking Original (N+1 Query)...")
    orig_times = []
    for _ in range(100):
        start = time.perf_counter()
        run_query_original(db, valor_id)
        end = time.perf_counter()
        orig_times.append((end - start) * 1000)

    print(f"Original Time: {statistics.mean(orig_times):.2f} ms")

    print("Benchmarking Optimized (in_ Query)...")
    opt_times = []
    for _ in range(100):
        start = time.perf_counter()
        run_query_optimized(db, valor_id)
        end = time.perf_counter()
        opt_times.append((end - start) * 1000)

    print(f"Optimized Time: {statistics.mean(opt_times):.2f} ms")

    improvement = ((statistics.mean(orig_times) - statistics.mean(opt_times)) / statistics.mean(orig_times)) * 100
    print(f"Improvement: {improvement:.2f}%")

    db.close()

if __name__ == "__main__":
    main()
