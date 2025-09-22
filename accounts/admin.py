from django.contrib import admin

from .models import Profile, Connection, AttributeVisibility


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'public_id', 'name', 'username', 'owner', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('public_id', 'name', 'username', 'owner__username', 'owner__email')
    fieldsets = (
        ('Basic Info', {
            'fields': ('owner', 'public_id', 'name', 'username')
        }),
        ('Custom Attributes', {
            'fields': ('custom_attributes',),
        }),
    )


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'from_profile',
        'to_profile',
        'status',
        'created_at',
    )
    list_filter = ('status',)
    search_fields = (
        'from_profile__name',
        'to_profile__name',
        'from_profile__owner__username',
        'to_profile__owner__username',
    )


@admin.register(AttributeVisibility)
class AttributeVisibilityAdmin(admin.ModelAdmin):
    list_display = ('id', 'profile', 'viewer_profile', 'attribute_name', 'is_visible', 'created_at')
    list_filter = ('is_visible', 'attribute_name')
    search_fields = ('profile__name', 'viewer_profile__name', 'attribute_name')

