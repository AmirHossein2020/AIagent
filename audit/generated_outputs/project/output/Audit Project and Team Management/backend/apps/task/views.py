from rest_framework import viewsets, status
from rest_framework.response import Response

from .models import Task
from .serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows tasks to be viewed or edited.
    """
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def _normalize_due_date(self, value):
        """
        Accepts various date/datetime string formats and returns a string
        in the ISO 8601 date format (YYYY-MM-DD) expected by the serializer.
        """
        try:
            from datetime import datetime

            if isinstance(value, str):
                # Handle trailing 'Z' timezone indicator
                if value.endswith("Z"):
                    value = value[:-1] + "+00:00"
                parsed = datetime.fromisoformat(value)
                return parsed.date().isoformat()
        except Exception:
            pass
        return value

    def _prepare_data(self, data):
        """
        Normalise the due_date field in the incoming data.
        """
        due_date = data.get("due_date")
        if due_date is not None:
            data["due_date"] = self._normalize_due_date(due_date)
        return data

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        data = self._prepare_data(data)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data, status=status.HTTP_201_CREATED, headers=headers
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        data = request.data.copy()
        data = self._prepare_data(data)

        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)