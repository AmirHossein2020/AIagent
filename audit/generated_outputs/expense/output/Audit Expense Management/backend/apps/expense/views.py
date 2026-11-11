from datetime import datetime

from rest_framework import viewsets, status
from rest_framework.response import Response

from .models import Expense
from .serializers import ExpenseSerializer


class ExpenseViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows expenses to be viewed or edited.
    """
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer

    def create(self, request, *args, **kwargs):
        """
        Override create to ensure the `spent_on` field is in YYYY-MM-DD format.
        The frontend may send an ISO 8601 datetime string (e.g., "2023-08-01T00:00:00Z"),
        which the serializer rejects. We normalise it to a date string before validation.
        """
        data = request.data.copy()

        spent_on = data.get("spent_on")
        if spent_on:
            # Handle ISO 8601 datetime strings that may include a trailing 'Z'
            try:
                # Replace trailing 'Z' with '+00:00' to make it ISO 8601 compliant for fromisoformat
                iso_str = spent_on.replace("Z", "+00:00")
                dt = datetime.fromisoformat(iso_str)
                # Convert to date string in YYYY-MM-DD format
                data["spent_on"] = dt.date().isoformat()
            except (ValueError, TypeError):
                # If parsing fails, let the serializer raise a validation error
                pass

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)