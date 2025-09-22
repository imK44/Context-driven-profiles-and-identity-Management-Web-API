from django.test import TestCase
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.core.exceptions import ValidationError
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.authtoken.models import Token
from .models import Profile, Tag, ProfileTag, TagRequest, Connection, AttributeVisibility, InformationRequest


class ProfileModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_profile_creation(self):
        """Test basic profile creation."""
        profile = Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1'
        )
        
        self.assertEqual(profile.owner, self.user)
        self.assertEqual(profile.name, 'Test Profile')
        self.assertEqual(profile.username, 'testuser1')
        self.assertIsNotNone(profile.public_id)
        self.assertEqual(len(profile.public_id), 10)

    def test_public_id_generation(self):
        """Test that public_id is automatically generated and unique."""
        profile1 = Profile.objects.create(
            owner=self.user,
            name='Test Profile 1',
            username='testuser1'
        )
        profile2 = Profile.objects.create(
            owner=self.user,
            name='Test Profile 2',
            username='testuser2'
        )

        self.assertIsNotNone(profile1.public_id)
        self.assertIsNotNone(profile2.public_id)
        self.assertNotEqual(profile1.public_id, profile2.public_id)
        self.assertEqual(len(profile1.public_id), 10)

    def test_unique_constraints(self):
        """Test that database constraints are properly enforced."""
        Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1'
        )

        # Should raise IntegrityError for duplicate profile name per owner
        with self.assertRaises(IntegrityError):
            Profile.objects.create(
                owner=self.user,
                name='Test Profile',  # Duplicate name
                username='testuser2'
            )

    def test_custom_attributes(self):
        """Test custom attributes functionality."""
        profile = Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1',
            custom_attributes={
                'bio': 'Software Engineer',
                'location': 'San Francisco',
                'skills': ['Python', 'Django', 'React']
            }
        )
        
        self.assertEqual(profile.custom_attributes['bio'], 'Software Engineer')
        self.assertEqual(profile.custom_attributes['location'], 'San Francisco')
        self.assertEqual(len(profile.custom_attributes['skills']), 3)


class TagModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1'
        )

    def test_public_tag_creation(self):
        """Test public tag creation."""
        tag = Tag.objects.create(
            name='python',
            description='Python programming language',
            tag_type='public'
        )
        
        self.assertEqual(tag.name, 'python')
        self.assertEqual(tag.tag_type, 'public')
        self.assertIsNone(tag.owner)
        self.assertIsNone(tag.created_by_profile)

    def test_private_tag_creation(self):
        """Test private tag creation."""
        tag = Tag.objects.create(
            name='my_skill',
            description='My personal skill',
            tag_type='private',
            owner=self.user,
            created_by_profile=self.profile
        )
        
        self.assertEqual(tag.name, 'my_skill')
        self.assertEqual(tag.tag_type, 'private')
        self.assertEqual(tag.owner, self.user)
        self.assertEqual(tag.created_by_profile, self.profile)

    def test_tag_constraints(self):
        """Test tag model constraints."""
        # Public tag should not have owner
        with self.assertRaises(IntegrityError):
            Tag.objects.create(
                name='invalid_public',
                tag_type='public',
                owner=self.user  # This should fail
            )


class ConnectionModelTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        self.profile1 = Profile.objects.create(
            owner=self.user1,
            name='Profile 1',
            username='profile1'
        )
        self.profile2 = Profile.objects.create(
            owner=self.user2,
            name='Profile 2',
            username='profile2'
        )

    def test_connection_creation(self):
        """Test basic connection creation."""
        connection = Connection.objects.create(
            from_profile=self.profile1,
            to_profile=self.profile2,
            status=Connection.Status.PENDING
        )
        
        self.assertEqual(connection.from_profile, self.profile1)
        self.assertEqual(connection.to_profile, self.profile2)
        self.assertEqual(connection.status, Connection.Status.PENDING)

    def test_self_connection_prevention(self):
        """Test that self-connections are prevented."""
        with self.assertRaises(IntegrityError):
            Connection.objects.create(
                from_profile=self.profile1,
                to_profile=self.profile1,  # Same profile
                status=Connection.Status.PENDING
            )


class ProfileTagModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.profile = Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1'
        )
        self.tag = Tag.objects.create(
            name='python',
            description='Python programming',
            tag_type='public'
        )

    def test_profile_tag_creation(self):
        """Test ProfileTag creation."""
        profile_tag = ProfileTag.objects.create(
            profile=self.profile,
            tag=self.tag
        )
        
        self.assertEqual(profile_tag.profile, self.profile)
        self.assertEqual(profile_tag.tag, self.tag)

    def test_unique_profile_tag_constraint(self):
        """Test that duplicate profile-tag pairs are prevented."""
        ProfileTag.objects.create(
            profile=self.profile,
            tag=self.tag
        )
        
        with self.assertRaises(IntegrityError):
            ProfileTag.objects.create(
                profile=self.profile,
                tag=self.tag  # Duplicate
            )


class TagRequestModelTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        self.profile1 = Profile.objects.create(
            owner=self.user1,
            name='Profile 1',
            username='profile1'
        )
        self.profile2 = Profile.objects.create(
            owner=self.user2,
            name='Profile 2',
            username='profile2'
        )
        self.private_tag = Tag.objects.create(
            name='exclusive_skill',
            tag_type='private',
            owner=self.user1,
            created_by_profile=self.profile1
        )

    def test_tag_request_creation(self):
        """Test TagRequest creation."""
        tag_request = TagRequest.objects.create(
            requester_profile=self.profile2,
            target_profile=self.profile1,
            tag=self.private_tag,
            message="I would like to add this skill tag"
        )
        
        self.assertEqual(tag_request.requester_profile, self.profile2)
        self.assertEqual(tag_request.target_profile, self.profile1)
        self.assertEqual(tag_request.tag, self.private_tag)
        self.assertEqual(tag_request.status, TagRequest.Status.PENDING)

    def test_unique_tag_request_constraint(self):
        """Test that duplicate tag requests are prevented."""
        TagRequest.objects.create(
            requester_profile=self.profile2,
            target_profile=self.profile1,
            tag=self.private_tag
        )
        
        with self.assertRaises(IntegrityError):
            TagRequest.objects.create(
                requester_profile=self.profile2,
                target_profile=self.profile1,
                tag=self.private_tag  # Duplicate
            )


class APITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_profile_list_api(self):
        """Test profile list API endpoint."""
        Profile.objects.create(
            owner=self.user,
            name='Test Profile',
            username='testuser1'
        )
        
        response = self.client.get('/api/me/profiles/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_profile_creation_api(self):
        """Test profile creation via API."""
        data = {
            'name': 'New Profile',
            'username': 'newprofile',
            'custom_attributes': {
                'bio': 'Test bio',
                'location': 'Test City'
            }
        }
        
        response = self.client.post('/api/me/profiles/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Profile.objects.count(), 1)

    def test_unauthorized_access(self):
        """Test that unauthorized access is blocked."""
        self.client.credentials()  # Remove authentication
        response = self.client.get('/api/me/profiles/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)