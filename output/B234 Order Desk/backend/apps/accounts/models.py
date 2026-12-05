"""The generated user: session identity plus the server-side tenant boundary."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Tenant identity is read from here, never from the request body."""

    email = models.EmailField(blank=True)
    tenant_id = models.IntegerField(null=True, blank=True, db_index=True)

