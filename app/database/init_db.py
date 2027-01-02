from sqlalchemy import text
from app.database.session import async_engine, Base
from app.database.models import Route, Price, Alert

async def init_database():
    async with async_engine.begin() as conn:
        # 1. Crear todas las tablas definidas en models.py
        await conn.run_sync(Base.metadata.create_all)
        
        # 2. TimescaleDB está desactivado temporalmente para la Semana 1.
        # (Requiere que 'captured_at' sea parte de la clave primaria, lo cual 
        # complica el auto-incremento en SQLAlchemy. Lo activaremos en la Semana 3).
        
        print("✅ Base de datos inicializada correctamente (Modo PostgreSQL estándar).")