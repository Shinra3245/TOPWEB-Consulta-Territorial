"""Modelos ORM de persistencia relacional en PostgreSQL (Fase B3).

En la siguiente etapa (B3), este módulo definirá las clases SQLAlchemy:
- Usuario: UID Firebase único, nombre, correo, rol ('consulta' | 'administrador').
- Localidad: id (PK), clave_oficial (CVEGEO 9 dígitos texto), nombre, municipio, latitud, longitud.
- Indicador: clave (PK), descripcion, unidad, universo.
- Fuente: codigo (PK), institucion, titulo, enlace, edicion, fecha_consulta.
- Observacion: id (PK), FK localidad, FK indicador, FK fuente, periodo, valor (nullable), estado.

No se crean migraciones vacías en esta etapa base para mantener el repositorio limpio.
"""
