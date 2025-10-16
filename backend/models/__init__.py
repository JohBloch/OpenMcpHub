"""Models package: re-export SQLModel-based models.

All legacy SQLAlchemy declarative models have been removed to enforce a single
source of truth using SQLModel. Import from this package to access the
SQLModel table / schema definitions defined in ``sqlmodel_models``.
"""

from .sqlmodel_models import *  # noqa: F401,F403