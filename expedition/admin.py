"""
Unit V: Django Admin.

The admin is generated from the models; the classes below only configure how
records are listed, filtered and searched. Users and Groups are managed with
the built-in Django admin screens.
"""

from django.contrib import admin

from .models import Asset, AssetCategory, BaseCamp, Cargo, Expedition, Personnel, Service


@admin.register(BaseCamp)
class BaseCampAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'region', 'status', 'established_on')
    list_filter = ('status', 'region')
    search_fields = ('name', 'code', 'region')
    readonly_fields = ('code',)


@admin.register(Expedition)
class ExpeditionAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'destination', 'base_camp', 'status', 'start_date', 'end_date')
    list_filter = ('status', 'base_camp', 'start_date')
    search_fields = ('code', 'name', 'destination')
    date_hierarchy = 'start_date'
    autocomplete_fields = ('base_camp', 'leader')
    fieldsets = (
        ('Mission', {'fields': ('code', 'name', 'destination', 'base_camp', 'leader')}),
        ('Schedule', {'fields': ('start_date', 'end_date', 'status')}),
        ('Details', {'fields': ('description',)}),
    )


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'is_featured')
    list_filter = ('is_featured',)
    search_fields = ('name', 'tagline')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ('tag', 'name', 'category', 'base_camp', 'status', 'condition', 'value_usd')
    list_filter = ('status', 'condition', 'category', 'base_camp')
    search_fields = ('tag', 'name', 'notes')
    autocomplete_fields = ('category', 'base_camp', 'expedition', 'assigned_to')
    actions = ('mark_ready', 'mark_maintenance')

    @admin.action(description='Mark selected assets as ready')
    def mark_ready(self, request, queryset):
        updated = queryset.update(status=Asset.STATUS_READY)
        self.message_user(request, f'{updated} asset(s) marked ready.')

    @admin.action(description='Mark selected assets as maintenance')
    def mark_maintenance(self, request, queryset):
        updated = queryset.update(status=Asset.STATUS_MAINTENANCE)
        self.message_user(request, f'{updated} asset(s) sent to maintenance.')


@admin.register(Cargo)
class CargoAdmin(admin.ModelAdmin):
    list_display = ('reference', 'description', 'expedition', 'weight_kg', 'status', 'eta')
    list_filter = ('status', 'expedition')
    search_fields = ('reference', 'description', 'sender_name')
    date_hierarchy = 'created_at'


@admin.register(Personnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'role', 'expedition', 'base_camp', 'joined_on')
    list_filter = ('role', 'expedition', 'base_camp')
    search_fields = ('full_name', 'email', 'phone')


admin.site.site_header = 'NORTHSTAR Polar Operations'
admin.site.site_title = 'NORTHSTAR Admin'
admin.site.index_title = 'Expedition logistics and asset management'
