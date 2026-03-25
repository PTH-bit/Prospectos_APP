import time
import uuid
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base

Base = declarative_base()

class Prospecto(Base):
    __tablename__ = 'prospectos'
    id = Column(Integer, primary_key=True)
    destino = Column(String)

engine = create_engine('sqlite:///:memory:')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

# Setup initial data
session = Session()
print("Inserting 10,000 records...")
session.add_all([Prospecto(destino="old_dest") for _ in range(10000)])
session.commit()
print("Data inserted.")

# Test baseline: Loop update
session = Session()
start_time = time.time()
prospectos = session.query(Prospecto).filter(Prospecto.destino == "old_dest").all()
for p in prospectos:
    p.destino = "new_dest"
session.commit()
baseline_time = time.time() - start_time
print(f"Baseline (loop update): {baseline_time:.4f} seconds")

# Setup data again
session = Session()
session.query(Prospecto).delete()
session.add_all([Prospecto(destino="old_dest") for _ in range(10000)])
session.commit()

# Test optimized: Bulk update
session = Session()
start_time = time.time()
count = session.query(Prospecto).filter(Prospecto.destino == "old_dest").update(
    {Prospecto.destino: "new_dest"}, synchronize_session=False
)
session.commit()
optimized_time = time.time() - start_time
print(f"Optimized (bulk update): {optimized_time:.4f} seconds")
print(f"Rows updated: {count}")
print(f"Speedup: {baseline_time / optimized_time:.2f}x")
