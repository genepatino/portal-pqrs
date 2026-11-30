"""Print the SQL that SQLAlchemy would generate for the models, without connecting to a database.

Usage, from backend/ with the virtualenv active:
    python -m scripts.show_schema
"""

from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateIndex, CreateTable

from app import models  # noqa: F401  (importing it registers the models in Base)
from app.database import Base

# Validates the relationships: a misconfigured relationship fails here.
configure_mappers()

dialect = postgresql.dialect()

for table in Base.metadata.sorted_tables:
    print(CreateTable(table).compile(dialect=dialect))
    for index in table.indexes:
        print(f"{CreateIndex(index).compile(dialect=dialect)};")
    print()

print("-- Relationships")
for mapper in Base.registry.mappers:
    for rel in inspect(mapper).relationships:
        target = rel.mapper.class_.__name__
        kind = "list" if rel.uselist else "one"
        print(f"-- {mapper.class_.__name__}.{rel.key} -> {target} ({kind})")
