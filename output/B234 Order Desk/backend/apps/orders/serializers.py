"""Explicit serializers: every writable field is a decision, not a default."""

from rest_framework import serializers

from .models import Order
from apps.customers.models import Customer as CustomerModel



class OrderSerializer(serializers.ModelSerializer):
    customer_id = serializers.PrimaryKeyRelatedField(source="customer", queryset=CustomerModel.objects.all())

    class Meta:
        model = Order
        fields = ["id", "name", "quantity", "status", "owner", "tenant", "note", "customer_id"]
        read_only_fields = ["owner", "status", "tenant"]

    def get_fields(self):
        """A relation may only point at a row this caller can already see."""
        fields = super().get_fields()
        request = self.context.get("request")
        actor = getattr(request, "user", None)
        tenant = (
            getattr(actor, "tenant_id", None)
            if actor is not None and actor.is_authenticated
            else None
        )
        fields["customer_id"].queryset = CustomerModel.objects.none()
        if tenant is not None:
            fields["customer_id"].queryset = CustomerModel.objects.filter(
                tenant=tenant
            )
        return fields

