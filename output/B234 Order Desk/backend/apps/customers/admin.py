"""Admin: registered resources only, and never a tenant-isolation bypass."""

from django.contrib import admin

from .models import Customer



@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "tenant",)
    readonly_fields = ("owner", "tenant",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if request.user.is_superuser:
            return queryset
        if request.user.tenant_id is None:
            return queryset.none()
        return queryset.filter(tenant=request.user.tenant_id)

