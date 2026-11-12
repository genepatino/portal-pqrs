"""Convierte en funcionario a un usuario que ya existe.

Uso, desde backend/ con el entorno activo y la base de datos levantada:
    python -m scripts.crear_funcionario correo@ejemplo.com
"""

import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Rol, Usuario

if len(sys.argv) != 2:
    print("Uso: python -m scripts.crear_funcionario <email>")
    sys.exit(1)

email = sys.argv[1].lower()

with SessionLocal() as db:
    usuario = db.scalar(select(Usuario).where(Usuario.email == email))

    if usuario is None:
        print(f"No existe un usuario con el email {email}")
        sys.exit(1)

    if usuario.rol == Rol.funcionario:
        print(f"{usuario.nombre} ({email}) ya es funcionario")
        sys.exit(0)

    usuario.rol = Rol.funcionario
    db.commit()
    print(f"{usuario.nombre} ({email}) ahora es funcionario")
