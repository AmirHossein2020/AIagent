from rest_framework import serializers

from .models import Book
from apps.loan.serializers import LoanSerializer


class BookSerializer(serializers.ModelSerializer):
    loans = LoanSerializer(many=True, read_only=True)

    class Meta:
        model = Book
        fields = ["id", "title", "publication_date", "isbn", "authors", "created_at", "loans"]
        read_only_fields = ["id", "created_at", "loans"]
