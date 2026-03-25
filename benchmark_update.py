import time
import sqlalchemy
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

class DummyModel(Base):
    __tablename__ = 'dummy_model'
    id = Column(Integer, primary_key=True)
    value1 = Column(Integer)
    value2 = Column(Integer)

engine = create_engine('sqlite:///:memory:')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# Insert 10,000 records
for i in range(10000):
    session.add(DummyModel(value1=1, value2=1))
session.commit()

# Benchmark loop update
start_time = time.time()
objects = session.query(DummyModel).filter(DummyModel.value1 == 1).all()
count = 0
for obj in objects:
    obj.value1 = 2
    obj.value2 = 2
    count += 1
session.commit()
loop_time = time.time() - start_time
print(f"Loop update time: {loop_time:.4f}s for {count} records")

# Insert 10,000 records again
for i in range(10000):
    session.add(DummyModel(value1=3, value2=3))
session.commit()

# Benchmark bulk update
start_time = time.time()
count = session.query(DummyModel).filter(DummyModel.value1 == 3).update({
    DummyModel.value1: 4,
    DummyModel.value2: 4
}, synchronize_session=False)
session.commit()
bulk_time = time.time() - start_time
print(f"Bulk update time: {bulk_time:.4f}s for {count} records")

print(f"Improvement: {loop_time / bulk_time:.2f}x faster")
