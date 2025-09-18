from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import NetworkNode, Product


@admin.register(NetworkNode)
class NetworkNodeAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "type",
        "city",
        "country",
        "supplier_link",
        "debt_to_supplier",
        "created_at",
    )
    list_filter = ("type", "city", "country")
    search_fields = ("name", "email", "country", "city", "street", "house_number")
    readonly_fields = ("created_at",)
    actions = ["clear_debt"]

    def supplier_link(self, obj):
        """HTML-ссылка на карточку поставщика в админке (или «—», если нет)."""
        if not obj.supplier:
            return "—"
        s = obj.supplier
        url = reverse(
            f"admin:{s._meta.app_label}_{s._meta.model_name}_change", args=[s.pk]
        )
        return format_html('<a href="{}">{}</a>', url, s.name)

    supplier_link.short_description = "Поставщик"

    @admin.action(description="Очистить задолженность перед поставщиком")
    def clear_debt(self, request, queryset):
        """Ставит debt_to_supplier = 0 у выбранных объектов."""
        updated = queryset.update(debt_to_supplier=0)
        self.message_user(request, f"Обнулено задолженностей: {updated}")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "model", "owner", "release_date")
    list_filter = ("release_date", "owner__city", "owner__country")
    search_fields = ("title", "model", "owner__name")
