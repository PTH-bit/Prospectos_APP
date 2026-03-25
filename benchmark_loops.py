import timeit
import random

class Cliente:
    def __init__(self, nombre, apellido, correo, fecha, numero, direccion):
        self.nombre = nombre
        self.apellido = apellido
        self.correo_electronico = correo
        self.fecha_nacimiento = fecha
        self.numero_identificacion = numero
        self.direccion = direccion

def generate_clientes(n):
    clientes = []
    for i in range(n):
        # Sparse data
        clientes.append(Cliente(
            nombre=f"Nombre{i}" if random.random() > 0.8 else None,
            apellido=f"Apellido{i}" if random.random() > 0.8 else None,
            correo=f"correo{i}@test.com" if random.random() > 0.8 else None,
            fecha=f"2000-01-0{i%9+1}" if random.random() > 0.8 else None,
            numero=f"ID{i}" if random.random() > 0.8 else None,
            direccion=f"Dir {i}" if random.random() > 0.8 else None,
        ))
    return clientes

def test_original(clientes):
    nombre_final = None
    apellido_final = None
    email_final = None

    if not nombre_final and clientes:
        for cliente in clientes:
            if cliente.nombre:
                nombre_final = cliente.nombre
                break

    if not apellido_final and clientes:
        for cliente in clientes:
            if cliente.apellido:
                apellido_final = cliente.apellido
                break

    if not email_final and clientes:
        for cliente in clientes:
            if cliente.correo_electronico:
                email_final = cliente.correo_electronico
                break

    fecha_nacimiento_final = None
    numero_identificacion_final = None
    direccion_final = None

    if clientes:
        for cliente in clientes:
            if cliente.fecha_nacimiento and not fecha_nacimiento_final:
                fecha_nacimiento_final = cliente.fecha_nacimiento
            if cliente.numero_identificacion and not numero_identificacion_final:
                numero_identificacion_final = cliente.numero_identificacion
            if cliente.direccion and not direccion_final:
                direccion_final = cliente.direccion

    return nombre_final, apellido_final, email_final, fecha_nacimiento_final, numero_identificacion_final, direccion_final

def test_optimized(clientes):
    nombre_final = None
    apellido_final = None
    email_final = None
    fecha_nacimiento_final = None
    numero_identificacion_final = None
    direccion_final = None

    if clientes:
        for cliente in clientes:
            if not nombre_final and cliente.nombre:
                nombre_final = cliente.nombre
            if not apellido_final and cliente.apellido:
                apellido_final = cliente.apellido
            if not email_final and cliente.correo_electronico:
                email_final = cliente.correo_electronico
            if not fecha_nacimiento_final and cliente.fecha_nacimiento:
                fecha_nacimiento_final = cliente.fecha_nacimiento
            if not numero_identificacion_final and cliente.numero_identificacion:
                numero_identificacion_final = cliente.numero_identificacion
            if not direccion_final and cliente.direccion:
                direccion_final = cliente.direccion

            if (nombre_final and apellido_final and email_final and
                fecha_nacimiento_final and numero_identificacion_final and direccion_final):
                break

    return nombre_final, apellido_final, email_final, fecha_nacimiento_final, numero_identificacion_final, direccion_final

clientes = generate_clientes(100)

assert test_original(clientes) == test_optimized(clientes)

original_time = timeit.timeit(lambda: test_original(clientes), number=10000)
optimized_time = timeit.timeit(lambda: test_optimized(clientes), number=10000)

print(f"Original: {original_time:.4f} s")
print(f"Optimized: {optimized_time:.4f} s")
print(f"Improvement: {(original_time - optimized_time) / original_time * 100:.2f}%")
