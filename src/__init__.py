import os

# Windows (Smart App Control) puede bloquear las extensiones compiladas de SQLAlchemy.
# Con esto usa su version en Python puro: funciona igual, solo un poco mas lento.
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT_RUNTIME", "1")