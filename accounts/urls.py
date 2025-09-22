from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserRegistrationView, MeView, ProfileViewSet, ProfileSearchView, ProfileSpecificSearchView,
    ProfileVisibilityViewSet, ProfileDetailView,
    ProfileConnectionsView, ProfileInformationRequestsView,
    TagViewSet, TagSearchView, PopularTagsView, ProfileTagViewSet, ProfileTagSearchView,
    AdvancedTagSearchView, TagRequestViewSet, TagRequestInboxView, TagRequestResponseView
)

# Create router for viewsets
router = DefaultRouter()
router.register(r'api/me/profiles', ProfileViewSet, basename='profiles')
router.register(r'api/tags', TagViewSet, basename='tags')

urlpatterns = [
    # Authentication endpoints
    path('api/register/', UserRegistrationView.as_view(), name='register'),
    path('api/me/', MeView.as_view(), name='me'),
    
    # Public profile endpoints
    path('api/profiles/search/', ProfileSearchView.as_view(), name='profile-search'),
    path('api/profiles/<int:profile_id>/', ProfileDetailView.as_view(), name='profile-detail'),
    
    # Profile-centric connection management
    path('api/me/profiles/<int:profile_id>/connections/', ProfileConnectionsView.as_view(), name='profile-connections'),
    path('api/me/profiles/<int:profile_id>/connections/<int:connection_id>/', ProfileConnectionsView.as_view(), name='profile-connection-detail'),
    
    # Profile-centric search
    path('api/me/profiles/<int:profile_id>/search/', ProfileSpecificSearchView.as_view(), name='profile-specific-search'),
    
    # Profile-centric visibility management
    path('api/me/profiles/<int:profile_id>/visibility/', ProfileVisibilityViewSet.as_view({'get': 'list', 'post': 'create'}), name='profile-visibility'),
    path('api/me/profiles/<int:profile_id>/visibility/<int:pk>/', ProfileVisibilityViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='profile-visibility-detail'),
    
    # Profile-centric information request management
    path('api/me/profiles/<int:profile_id>/information-requests/', ProfileInformationRequestsView.as_view(), name='profile-information-requests'),
    path('api/me/profiles/<int:profile_id>/information-requests/<int:request_id>/', ProfileInformationRequestsView.as_view(), name='profile-information-request-detail'),
    
    # Tag management endpoints
    path('api/tags/search/', TagSearchView.as_view(), name='tag-search'),
    path('api/tags/popular/', PopularTagsView.as_view(), name='popular-tags'),
    
    # Profile-tag management endpoints
    path('api/me/profiles/<int:profile_id>/tags/', ProfileTagViewSet.as_view({'get': 'list', 'post': 'create'}), name='profile-tags'),
    path('api/me/profiles/<int:profile_id>/tags/<int:pk>/', ProfileTagViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'}), name='profile-tag-detail'),
    
    # Profile search by tags
    path('api/me/profiles/<int:profile_id>/search/tags/', ProfileTagSearchView.as_view(), name='profile-tag-search'),
    
    # Advanced tag search
    path('api/tags/advanced/', AdvancedTagSearchView.as_view(), name='advanced-tag-search'),
    
    # Tag request management
    path('api/me/profiles/<int:profile_id>/tag-requests/', TagRequestViewSet.as_view({'get': 'list', 'post': 'create'}), name='tag-requests'),
    path('api/me/profiles/<int:profile_id>/tag-requests/<int:pk>/', TagRequestViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'}), name='tag-request-detail'),
    path('api/me/profiles/<int:profile_id>/tag-requests/inbox/', TagRequestInboxView.as_view(), name='tag-request-inbox'),
    path('api/me/profiles/<int:profile_id>/tag-requests/<int:request_id>/respond/', TagRequestResponseView.as_view(), name='tag-request-response'),
    
    path('', include(router.urls)),
]
