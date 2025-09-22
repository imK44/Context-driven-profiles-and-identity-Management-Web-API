from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status, serializers
from rest_framework.viewsets import ModelViewSet
from rest_framework.generics import ListAPIView
from django.db.models import Q, Count
from django.contrib.auth import authenticate
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from .serializers import UserRegistrationSerializer, UserSerializer, ProfileSerializer, ProfileSearchSerializer, ConnectionSerializer, AttributeVisibilitySerializer, ProfileWithVisibilitySerializer, InformationRequestSerializer, InformationRequestResponseSerializer, TagSerializer, ProfileTagSerializer, TagSearchSerializer, TagRequestSerializer, TagRequestResponseSerializer
from .models import Profile, Connection, AttributeVisibility, InformationRequest, Tag, ProfileTag, TagRequest


@method_decorator(csrf_exempt, name='dispatch')
class UserRegistrationView(APIView):
    """API endpoint for user registration."""
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Register a new user."""
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            # Generate JWT tokens for new user
            from rest_framework_simplejwt.tokens import RefreshToken
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'message': 'User created successfully'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(csrf_exempt, name='dispatch')
class UserLoginView(APIView):
    """API endpoint for user login."""
    
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Login user with username and password."""
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'error': 'Username and password are required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = authenticate(username=username, password=password)
        if user:
            # Get or create token for user
            from rest_framework.authtoken.models import Token
            token, created = Token.objects.get_or_create(user=user)
            
            return Response({
                'user': UserSerializer(user).data,
                'token': token.key,
                'message': 'Login successful'
            })
        else:
            return Response(
                {'error': 'Invalid credentials'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )


class MeView(APIView):
    """API endpoint for current user's basic information."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get current user's basic info."""
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    def put(self, request):
        """Update current user's basic info."""
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProfileViewSet(ModelViewSet):
    """ViewSet for managing user profiles."""
    
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return only the current user's profiles."""
        return Profile.objects.filter(owner=self.request.user).order_by('name')
    
    def perform_create(self, serializer):
        """Set the owner to the current user when creating a profile."""
        serializer.save(owner=self.request.user)


class ProfileSearchView(ListAPIView):
    """Search for profiles by username (public search) - DEPRECATED, use profile-specific search."""
    
    serializer_class = ProfileSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Search profiles by id (exact), username (icontains), or tag (fuzzy)."""
        id_query = self.request.query_params.get('id')
        public_id_query = self.request.query_params.get('public_id')
        username_query = self.request.query_params.get('username', '')
        tag_query = self.request.query_params.get('tag', '')

        qs = Profile.objects.all()

        if id_query:
            # Exact match on id; if invalid id, return empty
            try:
                qs = qs.filter(id=int(id_query))
            except (TypeError, ValueError):
                return Profile.objects.none()
        elif public_id_query:
            qs = qs.filter(public_id=public_id_query)
        elif username_query:
            # Case-insensitive partial on username
            qs = qs.filter(username__icontains=username_query)
        elif tag_query:
            # Search profiles by tag with fuzzy matching
            from django.db.models import Q
            # Find tags that contain the search term (case-insensitive)
            matching_tags = Tag.objects.filter(name__icontains=tag_query)
            if matching_tags.exists():
                # Get profiles that have any of the matching tags
                qs = qs.filter(profile_tags__tag__in=matching_tags).distinct()
            else:
                return Profile.objects.none()
        else:
            return Profile.objects.none()

        return qs.exclude(owner=self.request.user).order_by('username')


class ProfileSpecificSearchView(ListAPIView):
    """Search for profiles from a specific profile's context."""
    
    serializer_class = ProfileSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Search profiles by id (exact) or username (icontains) from profile context."""
        profile_id = self.kwargs['profile_id']
        
        # Verify the profile belongs to the user
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return Profile.objects.none()
        
        # Get search parameters
        id_query = self.request.query_params.get('id')
        public_id_query = self.request.query_params.get('public_id')
        username_query = self.request.query_params.get('username', '')
        tag_query = self.request.query_params.get('tag', '')

        qs = Profile.objects.all()

        if id_query:
            # Exact match on id; if invalid id, return empty
            try:
                qs = qs.filter(id=int(id_query))
            except (TypeError, ValueError):
                return Profile.objects.none()
        elif public_id_query:
            qs = qs.filter(public_id=public_id_query)
        elif username_query:
            # Case-insensitive partial on username
            qs = qs.filter(username__icontains=username_query)
        elif tag_query:
            # Search profiles by tag with fuzzy matching
            from django.db.models import Q
            # Find tags that contain the search term (case-insensitive)
            matching_tags = Tag.objects.filter(name__icontains=tag_query)
            if matching_tags.exists():
                # Get profiles that have any of the matching tags
                qs = qs.filter(profile_tags__tag__in=matching_tags).distinct()
            else:
                return Profile.objects.none()
        else:
            return Profile.objects.none()

        # Exclude the current user's profiles and return results
        return qs.exclude(owner=self.request.user).order_by('username')
    
    def get_serializer_context(self):
        """Add profile_id to serializer context for connection status calculation."""
        context = super().get_serializer_context()
        context['profile_id'] = self.kwargs['profile_id']
        return context


class OverallConnectionsView(APIView):
    """API endpoint for overall connections summary across all profiles."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get connections summary for all user profiles."""
        user_profiles = Profile.objects.filter(owner=request.user)
        
        profiles_data = []
        total_connections = 0
        total_connected = 0
        total_pending = 0
        
        for profile in user_profiles:
            # Get connection counts for this profile
            incoming = Connection.objects.filter(to_profile=profile)
            outgoing = Connection.objects.filter(from_profile=profile)
            
            connections_data = {
                "total": incoming.count() + outgoing.count(),
                "connected": incoming.filter(status='connected').count() + outgoing.filter(status='connected').count(),
                "pending_incoming": incoming.filter(status='pending').count(),
                "pending_outgoing": outgoing.filter(status='pending').count(),
                "rejected": incoming.filter(status='rejected').count() + outgoing.filter(status='rejected').count(),
                "blocked": incoming.filter(status='blocked').count() + outgoing.filter(status='blocked').count()
            }
            
            profile_data = {
                "profile_id": profile.id,
                "profile_name": profile.name,
                "profile_username": profile.username,
                "profile_public_id": profile.public_id,
                "connections": connections_data
            }
            
            profiles_data.append(profile_data)
            total_connections += connections_data["total"]
            total_connected += connections_data["connected"]
            total_pending += connections_data["pending_incoming"] + connections_data["pending_outgoing"]
        
        summary = {
            "total_profiles": len(profiles_data),
            "total_connections": total_connections,
            "total_connected": total_connected,
            "total_pending": total_pending
        }
        
        return Response({
            "profiles": profiles_data,
            "summary": summary
        })


class ProfileConnectionsView(APIView):
    """API endpoint for profile-specific connection management."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, profile_id, connection_id=None):
        """Get connections overview for a specific profile or a specific connection."""
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # If connection_id is provided, return specific connection
        if connection_id:
            try:
                connection = Connection.objects.filter(
                    Q(from_profile=profile) | Q(to_profile=profile)
                ).get(id=connection_id)
                
                # Serialize the specific connection
                serializer = ConnectionSerializer(connection, context={'request': request})
                return Response(serializer.data)
                
            except Connection.DoesNotExist:
                return Response(
                    {'error': 'Connection not found'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        
        # Otherwise, return connections overview
        # Get connection counts
        incoming = Connection.objects.filter(to_profile=profile)
        outgoing = Connection.objects.filter(from_profile=profile)
        
        connections_data = {
            "total": incoming.count() + outgoing.count(),
            "connected": incoming.filter(status='connected').count() + outgoing.filter(status='connected').count(),
            "pending_incoming": incoming.filter(status='pending').count(),
            "pending_outgoing": outgoing.filter(status='pending').count(),
            "rejected": incoming.filter(status='rejected').count() + outgoing.filter(status='rejected').count(),
            "blocked": incoming.filter(status='blocked').count() + outgoing.filter(status='blocked').count()
        }
        
        # Get recent activity with filtering
        queryset = Connection.objects.filter(
            Q(from_profile=profile) | Q(to_profile=profile)
        )
        
        # Apply filters based on query parameters
        status_filter = request.query_params.get('status')
        type_filter = request.query_params.get('type')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        if type_filter == 'incoming':
            queryset = queryset.filter(to_profile=profile)
        elif type_filter == 'outgoing':
            queryset = queryset.filter(from_profile=profile)
        
        recent_connections = queryset.order_by('-updated_at')[:10]
        
        recent_activity = []
        for conn in recent_connections:
            if conn.from_profile == profile:
                other_profile = conn.to_profile
                direction = "outgoing"
            else:
                other_profile = conn.from_profile
                direction = "incoming"
            
            recent_activity.append({
                "connection_id": conn.id,
                "status": conn.status,
                "direction": direction,
                "profile_id": other_profile.id,
                "profile_name": other_profile.name,
                "profile_username": other_profile.username,
                "profile_public_id": other_profile.public_id,
                "updated_at": conn.updated_at
            })
        
        return Response({
            "profile": {
                "id": profile.id,
                "name": profile.name,
                "username": profile.username,
                "public_id": profile.public_id
            },
            "connections": connections_data,
            "recent_activity": recent_activity
        })
    
    def post(self, request, profile_id):
        """Create a new connection from this profile."""
        try:
            from_profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get to_profile from request data (only public_id accepted)
        to_profile_public_id = request.data.get('to_profile')
        if not to_profile_public_id:
            return Response(
                {'error': 'to_profile (public_id) is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Find profile by public_id only
        try:
            to_profile = Profile.objects.get(public_id=to_profile_public_id)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Target profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if connection already exists
        existing_connection = Connection.objects.filter(
            Q(from_profile=from_profile, to_profile=to_profile) |
            Q(from_profile=to_profile, to_profile=from_profile)
        ).first()
        
        if existing_connection:
            return Response(
                {'error': 'Connection already exists between these profiles'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create new connection
        connection = Connection.objects.create(
            from_profile=from_profile,
            to_profile=to_profile,
            status='pending'
        )
        
        # Return created connection
        serializer = ConnectionSerializer(connection, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def patch(self, request, profile_id, connection_id=None):
        """Update connection status."""
        if not connection_id:
            return Response(
                {'error': 'Connection ID is required for status updates'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            connection = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile)
            ).get(id=connection_id)
        except Connection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get new status from request
        new_status = request.data.get('status')
        if not new_status:
            return Response(
                {'error': 'Status is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate status
        valid_statuses = ['pending', 'connected', 'rejected', 'blocked']
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update connection status
        connection.status = new_status
        connection.save()
        
        # Return updated connection
        serializer = ConnectionSerializer(connection, context={'request': request})
        return Response({
            'message': f'Connection status updated to {new_status}',
            'connection': serializer.data
        })
    
    def delete(self, request, profile_id, connection_id=None):
        """Delete a specific connection."""
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # If connection_id is provided, delete specific connection
        if connection_id:
            try:
                connection = Connection.objects.filter(
                    Q(from_profile=profile) | Q(to_profile=profile)
                ).get(id=connection_id)
            except Connection.DoesNotExist:
                return Response(
                    {'error': 'Connection not found'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Check if user can delete this connection
            # Only the sender can delete pending or accepted connections
            if connection.from_profile == profile:
                # User is the sender - can delete pending or accepted connections
                if connection.status in ['pending', 'connected']:
                    connection.delete()
                    return Response({'message': 'Connection deleted successfully'})
                else:
                    return Response(
                        {'error': 'Can only delete pending or connected connections'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                # User is the receiver - can only delete if they blocked it
                if connection.status == 'blocked':
                    connection.delete()
                    return Response({'message': 'Blocked connection removed successfully'})
                else:
                    return Response(
                        {'error': 'Can only remove blocked connections'}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        # If no connection_id, this should be handled by a different endpoint
        return Response(
            {'error': 'Connection ID required for deletion'}, 
            status=status.HTTP_400_BAD_REQUEST
        )


class ProfileConnectionsListView(ListAPIView):
    """API endpoint for listing connections for a specific profile with filtering."""
    
    serializer_class = ConnectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get connections for the specified profile."""
        profile_id = self.kwargs['profile_id']
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return Connection.objects.none()
        
        # Get connection type from URL
        connection_type = self.kwargs.get('connection_type', 'all')
        
        if connection_type == 'incoming':
            queryset = Connection.objects.filter(to_profile=profile)
        elif connection_type == 'outgoing':
            queryset = Connection.objects.filter(from_profile=profile)
        elif connection_type == 'connected':
            queryset = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile),
                status='connected'
            )
        elif connection_type == 'pending':
            queryset = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile),
                status='pending'
            )
        elif connection_type == 'rejected':
            queryset = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile),
                status='rejected'
            )
        elif connection_type == 'blocked':
            queryset = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile),
                status='blocked'
            )
        else:  # 'all'
            queryset = Connection.objects.filter(
                Q(from_profile=profile) | Q(to_profile=profile)
            )
        
        # Apply additional status filter if provided (for backward compatibility)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Apply search filter if provided
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(from_profile__name__icontains=search) |
                Q(from_profile__username__icontains=search) |
                Q(to_profile__name__icontains=search) |
                Q(to_profile__username__icontains=search)
            )
        
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ConnectionViewSet(ModelViewSet):
    """ViewSet for managing profile-to-profile connections."""
    
    serializer_class = ConnectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return connections involving the current user's profiles."""
        user_profiles = Profile.objects.filter(owner=self.request.user)
        
        return Connection.objects.filter(
            Q(from_profile__in=user_profiles) | Q(to_profile__in=user_profiles)
        ).order_by('-created_at')
    
    def perform_create(self, serializer):
        """Set the from_profile to the current user's profile."""
        # Get the from_profile from the request data
        from_profile_id = self.request.data.get('from_profile')
        if not from_profile_id:
            raise serializers.ValidationError("from_profile is required.")
        
        # Verify the profile belongs to the current user
        try:
            from_profile = Profile.objects.get(id=from_profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Invalid from_profile.")
        
        serializer.save(from_profile=from_profile)
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class IncomingConnectionsView(ListAPIView):
    """API endpoint for viewing incoming connection requests."""
    
    serializer_class = ConnectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get incoming connection requests for the current user's profiles."""
        user_profiles = Profile.objects.filter(owner=self.request.user)
        
        # Filter by status if provided
        status = self.request.query_params.get('status')
        queryset = Connection.objects.filter(to_profile__in=user_profiles)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class OutgoingConnectionsView(ListAPIView):
    """API endpoint for viewing outgoing connection requests."""
    
    serializer_class = ConnectionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get outgoing connection requests from the current user's profiles."""
        user_profiles = Profile.objects.filter(owner=self.request.user)
        
        # Filter by status if provided
        status = self.request.query_params.get('status')
        queryset = Connection.objects.filter(from_profile__in=user_profiles)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ConnectionStatusView(APIView):
    """RESTful endpoint for updating connection status."""
    
    permission_classes = [IsAuthenticated]
    
    def patch(self, request, connection_id):
        """Update connection status using PATCH method."""
        try:
            connection = Connection.objects.get(id=connection_id)
        except Connection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get the new status from request data
        new_status = request.data.get('status')
        if not new_status:
            return Response(
                {'error': 'status field is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate status
        valid_statuses = ['pending', 'connected', 'rejected', 'blocked']
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Invalid status. Valid statuses: {", ".join(valid_statuses)}'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check permissions and validate status transitions
        user_profiles = Profile.objects.filter(owner=request.user)
        current_status = connection.status
        
        # Permission checks
        if new_status in ['connected', 'rejected', 'blocked']:
            # Only the recipient can accept, reject, or block
            if connection.to_profile not in user_profiles:
                return Response(
                    {'error': 'You can only accept, reject, or block incoming connections'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
        elif new_status == 'pending':
            # Only the recipient can unblock (set back to pending)
            if connection.to_profile not in user_profiles:
                return Response(
                    {'error': 'You can only unblock connections you blocked'}, 
                    status=status.HTTP_403_FORBIDDEN
                )
        
        # Validate status transitions
        if new_status == 'connected' and current_status != 'pending':
            return Response(
                {'error': 'Can only accept pending connections'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        elif new_status == 'rejected' and current_status != 'pending':
            return Response(
                {'error': 'Can only reject pending connections'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        elif new_status == 'pending' and current_status != 'blocked':
            return Response(
                {'error': 'Can only unblock blocked connections'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update the connection
        connection.status = new_status
        connection.save()
        
        # Return updated connection
        serializer = ConnectionSerializer(connection, context={'request': request})
        return Response({
            'message': f'Connection status updated to {new_status}',
            'connection': serializer.data
        })
    
    def delete(self, request, connection_id):
        """Delete (cancel) a connection."""
        try:
            connection = Connection.objects.get(id=connection_id)
        except Connection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if user can cancel this connection
        user_profiles = Profile.objects.filter(owner=request.user)
        
        # Only the sender can cancel
        if connection.from_profile not in user_profiles:
            return Response(
                {'error': 'You can only cancel connections you sent'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Only allow canceling pending or accepted connections
        if connection.status not in ['pending', 'connected']:
            return Response(
                {'error': 'Can only cancel pending or connected connections'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        connection.delete()
        return Response({'message': 'Connection cancelled successfully'})


class ProfileVisibilityViewSet(ModelViewSet):
    """ViewSet for managing profile attribute visibility rules."""
    
    serializer_class = AttributeVisibilitySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return visibility rules for the specified profile."""
        profile_id = self.kwargs.get('profile_id')
        if not profile_id:
            return AttributeVisibility.objects.none()
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return AttributeVisibility.objects.none()
        
        return AttributeVisibility.objects.filter(profile=profile).order_by('-created_at')
    
    def get_serializer_context(self):
        """Add profile context to serializer."""
        context = super().get_serializer_context()
        context['request'] = self.request
        profile_id = self.kwargs.get('profile_id')
        
        if profile_id:
            try:
                profile = Profile.objects.get(id=profile_id, owner=self.request.user)
                context['profile'] = profile
            except Profile.DoesNotExist:
                pass
        
        return context


class ProfileDetailView(APIView):
    """API endpoint for viewing a specific profile with visibility rules applied."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, profile_id):
        """Get a specific profile with visibility rules applied."""
        try:
            profile = Profile.objects.get(id=profile_id)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ProfileWithVisibilitySerializer(profile, context={'request': request})
        return Response(serializer.data)


class InformationRequestViewSet(ModelViewSet):
    """ViewSet for managing information requests."""
    
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get information requests for the current user's profiles."""
        user_profiles = Profile.objects.filter(owner=self.request.user)
        return InformationRequest.objects.filter(
            Q(requester_profile__in=user_profiles) | Q(receiver_profile__in=user_profiles)
        ).order_by('-created_at')
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ['update', 'partial_update']:
            return InformationRequestResponseSerializer
        return InformationRequestSerializer
    
    def perform_create(self, serializer):
        """Set the requester profile from URL context."""
        profile_id = self.kwargs.get('profile_id')
        try:
            requester_profile = Profile.objects.get(id=profile_id, owner=self.request.user)
            serializer.save(requester_profile=requester_profile)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Profile not found")


class ProfileInformationRequestsView(APIView):
    """API endpoint for profile-specific information request management."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, profile_id, request_id=None):
        """Get information requests for a specific profile or a specific request."""
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # If request_id is provided, return specific request
        if request_id:
            try:
                info_request = InformationRequest.objects.filter(
                    Q(requester_profile=profile) | Q(receiver_profile=profile)
                ).get(id=request_id)
                
                serializer = InformationRequestSerializer(info_request, context={'request': request})
                return Response(serializer.data)
                
            except InformationRequest.DoesNotExist:
                return Response(
                    {'error': 'Information request not found'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        
        # Otherwise, return filtered requests based on query parameters
        requests = InformationRequest.objects.filter(
            Q(requester_profile=profile) | Q(receiver_profile=profile)
        )
        
        # Apply filters based on query parameters
        status_filter = request.query_params.get('status')
        type_filter = request.query_params.get('type')
        
        if status_filter:
            requests = requests.filter(status=status_filter)
        
        if type_filter:
            if type_filter == 'outgoing':
                requests = requests.filter(requester_profile=profile)
            elif type_filter == 'incoming':
                requests = requests.filter(receiver_profile=profile)
        
        requests = requests.order_by('-created_at')
        serializer = InformationRequestSerializer(requests, many=True, context={'request': request})
        
        return Response({
            'profile': {
                'id': profile.id,
                'name': profile.name,
                'username': profile.username,
                'public_id': profile.public_id
            },
            'requests': serializer.data,
            'count': requests.count(),
            'filters': {
                'status': status_filter,
                'type': type_filter
            }
        })
    
    def post(self, request, profile_id):
        """Create a new information request from this profile."""
        try:
            requester_profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = InformationRequestSerializer(
            data=request.data, 
            context={'request': request, 'profile_id': profile_id}
        )
        
        if serializer.is_valid():
            serializer.save(requester_profile=requester_profile)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def patch(self, request, profile_id, request_id):
        """Respond to an information request."""
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            info_request = InformationRequest.objects.filter(
                receiver_profile=profile
            ).get(id=request_id)
        except InformationRequest.DoesNotExist:
            return Response(
                {'error': 'Information request not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = InformationRequestResponseSerializer(
            info_request, 
            data=request.data, 
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, profile_id, request_id):
        """Cancel/delete an information request."""
        try:
            profile = Profile.objects.get(id=profile_id, owner=request.user)
        except Profile.DoesNotExist:
            return Response(
                {'error': 'Profile not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            info_request = InformationRequest.objects.filter(
                requester_profile=profile,
                status='active'
            ).get(id=request_id)
        except InformationRequest.DoesNotExist:
            return Response(
                {'error': 'Active information request not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        info_request.delete()
        return Response({'message': 'Information request cancelled successfully'})


class TagViewSet(ModelViewSet):
    """ViewSet for managing tags (both public and private)."""
    
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return tags based on user permissions."""
        return Tag.objects.filter(
            Q(tag_type='public') | Q(owner=self.request.user)
        ).order_by('name')
    
    def perform_create(self, serializer):
        """Create tag with validated data."""
        serializer.save()
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class TagSearchView(ListAPIView):
    """API endpoint for searching and suggesting tags."""
    
    serializer_class = TagSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Search tags by name with filtering."""
        search_query = self.request.query_params.get('search', '')
        tag_type = self.request.query_params.get('type', '')
        
        # Show all tags (both public and private) to all users
        queryset = Tag.objects.all()
        
        if search_query:
            queryset = queryset.filter(name__icontains=search_query)
        
        if tag_type:
            queryset = queryset.filter(tag_type=tag_type)
        
        return queryset.order_by('-usage_count', 'name')
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class PopularTagsView(ListAPIView):
    """API endpoint for getting popular tags."""
    
    serializer_class = TagSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get most popular tags."""
        limit = int(self.request.query_params.get('limit', 10))
        
        # Show all tags (both public and private) to all users
        return Tag.objects.all().annotate(
            usage_count=Count('profile_tags')
        ).order_by('-usage_count', 'name')[:limit]
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ProfileTagViewSet(ModelViewSet):
    """ViewSet for managing profile-tag relationships."""
    
    serializer_class = ProfileTagSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return profile-tag relationships for the specified profile."""
        profile_id = self.kwargs.get('profile_id')
        if not profile_id:
            return ProfileTag.objects.none()
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return ProfileTag.objects.none()
        
        return ProfileTag.objects.filter(profile=profile).order_by('-added_at')
    
    def perform_create(self, serializer):
        """Set the profile from URL context."""
        profile_id = self.kwargs.get('profile_id')
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
            
            # Check if profile-tag relationship already exists
            tag = serializer.validated_data.get('tag')
            if ProfileTag.objects.filter(profile=profile, tag=tag).exists():
                raise serializers.ValidationError("This profile already has this tag.")
            
            serializer.save(profile=profile)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Profile not found")
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ProfileTagSearchView(ListAPIView):
    """API endpoint for searching profiles by tags."""
    
    serializer_class = ProfileSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Search profiles by tags from profile context."""
        profile_id = self.kwargs['profile_id']
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return Profile.objects.none()
        
        tag_names = self.request.query_params.get('tags', '')
        if not tag_names:
            return Profile.objects.none()
        
        tag_list = [tag.strip() for tag in tag_names.split(',') if tag.strip()]
        
        profiles_with_tags = ProfileTag.objects.filter(
            tag__name__in=tag_list
        ).values_list('profile', flat=True)
        
        return Profile.objects.filter(
            id__in=profiles_with_tags
        ).exclude(owner=self.request.user).order_by('username')
    
    def get_serializer_context(self):
        """Add profile_id to serializer context for connection status calculation."""
        context = super().get_serializer_context()
        context['profile_id'] = self.kwargs['profile_id']
        return context


class AdvancedTagSearchView(ListAPIView):
    """Advanced tag search with multiple criteria."""
    
    serializer_class = TagSearchSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Search tags by multiple criteria."""
        search_query = self.request.query_params.get('search', '')
        creator_public_id = self.request.query_params.get('creator', '')
        tag_type = self.request.query_params.get('type', '')
        
        queryset = Tag.objects.all()
        
        # Filter by creator (if provided)
        if creator_public_id:
            try:
                creator_profile = Profile.objects.get(public_id=creator_public_id)
                queryset = queryset.filter(owner=creator_profile.owner)
            except Profile.DoesNotExist:
                return Tag.objects.none()
        
        # Filter by tag type
        if tag_type:
            queryset = queryset.filter(tag_type=tag_type)
        
        # Search by name
        if search_query:
            queryset = queryset.filter(name__icontains=search_query)
        
        # Show all tags (both public and private) to all users
        # Private tags are visible but require request to add
        
        return queryset.annotate(
            usage_count=Count('profile_tags')
        ).order_by('-usage_count', 'name')
    
    def get_serializer_context(self):
        """Add request to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class TagRequestViewSet(ModelViewSet):
    """ViewSet for managing tag requests."""
    
    serializer_class = TagRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return tag requests based on user permissions."""
        profile_id = self.kwargs.get('profile_id')
        if not profile_id:
            return TagRequest.objects.none()
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return TagRequest.objects.none()
        
        return TagRequest.objects.filter(requester_profile=profile).order_by('-created_at')
    
    def perform_create(self, serializer):
        """Create tag request with profile context."""
        profile_id = self.kwargs.get('profile_id')
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
            serializer.save(requester_profile=profile)
        except Profile.DoesNotExist:
            raise serializers.ValidationError("Profile not found")
    
    def get_serializer_context(self):
        """Add request and profile_id to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        context['profile_id'] = self.kwargs.get('profile_id')
        return context


class TagRequestInboxView(ListAPIView):
    """View for incoming tag requests (requests to tag user's profiles)."""
    
    serializer_class = TagRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Return tag requests targeting user's profiles."""
        profile_id = self.kwargs.get('profile_id')
        if not profile_id:
            return TagRequest.objects.none()
        
        try:
            profile = Profile.objects.get(id=profile_id, owner=self.request.user)
        except Profile.DoesNotExist:
            return TagRequest.objects.none()
        
        # Show requests for tags owned by this profile
        return TagRequest.objects.filter(tag__owner=profile.owner).order_by('-created_at')
    
    def get_serializer_context(self):
        """Add request and profile_id to serializer context."""
        context = super().get_serializer_context()
        context['request'] = self.request
        context['profile_id'] = self.kwargs.get('profile_id')
        return context


class TagRequestResponseView(APIView):
    """API endpoint for responding to tag requests."""
    
    permission_classes = [IsAuthenticated]
    
    def patch(self, request, profile_id, request_id):
        """Respond to a tag request."""
        try:
            tag_request = TagRequest.objects.get(
                id=request_id,
                tag__owner=request.user
            )
        except TagRequest.DoesNotExist:
            return Response(
                {"detail": "Tag request not found or you don't have permission to respond."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if tag_request.status != 'pending':
            return Response(
                {"detail": "This tag request has already been responded to."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = TagRequestResponseSerializer(tag_request, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
