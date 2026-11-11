from rest_framework import viewsets, status
from rest_framework.response import Response
from .serializers import MemberSerializer
from .models import Member
from datetime import datetime

class MemberViewSet(viewsets.ModelViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        joined_on = data.get("joined_on")
        if joined_on and isinstance(joined_on, str):
            # Attempt to parse ISO datetime strings and convert to YYYY-MM-DD
            try:
                # Handle trailing 'Z' for UTC
                if joined_on.endswith("Z"):
                    joined_on = joined_on[:-1] + "+00:00"
                dt = datetime.fromisoformat(joined_on)
                data["joined_on"] = dt.date().isoformat()
            except ValueError:
                # If parsing fails, leave the value unchanged; serializer will raise error
                pass

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)