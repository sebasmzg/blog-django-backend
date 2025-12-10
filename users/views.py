from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from users.serializers import RegistrationSerializer, LoginSerializer, UserSerializer

User = get_user_model()


class RegistrationView(APIView):
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="Register a new user",
        description="Create a new user account with email and password. First name and last name are optional. Auto-assigns default team and returns authentication token.",
        request=RegistrationSerializer,
        responses={
            201: OpenApiResponse(
                response=UserSerializer,
                description="User successfully created",
                examples=[
                    OpenApiExample(
                        'Success Response',
                        value={
                            'token': '9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b',
                            'user': {
                                'id': 1,
                                'email': 'user@example.com',
                                'first_name': 'Sebastian',
                                'last_name': 'Muñoz',
                                'team': {
                                    'id': 1,
                                    'name': 'Default Team',
                                    'description': 'Auto-assigned team for new users'
                                }
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Validation error",
                examples=[
                    OpenApiExample(
                        'Validation Error',
                        value={
                            'email': ['This field is required.'],
                            'password': ['This field is required.']
                        }
                    )
                ]
            )
        },
        examples=[
            OpenApiExample(
                'Registration Request (with names)',
                value={
                    'email': 'newuser@example.com',
                    'password': 'SecurePass123!',
                    'first_name': 'Sebastian',
                    'last_name': 'Muñoz'
                },
                request_only=True
            ),
            OpenApiExample(
                'Registration Request (minimal)',
                value={
                    'email': 'newuser@example.com',
                    'password': 'SecurePass123!'
                },
                request_only=True
            )
        ],
        tags=['Authentication']
    )
    def post(self, request):
        """Register a new user with hashed password and default team."""
        serializer = RegistrationSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """User login endpoint."""
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="Login user",
        description="Authenticate user with email and password. Returns authentication token on success.",
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(
                response=UserSerializer,
                description="Login successful",
                examples=[
                    OpenApiExample(
                        'Success Response',
                        value={
                            'token': '9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b',
                            'user': {
                                'id': 1,
                                'email': 'user@example.com',
                                'first_name': 'John',
                                'last_name': 'Doe',
                                'team': {
                                    'id': 1,
                                    'name': 'Engineering Team',
                                    'description': 'Software development team'
                                }
                            }
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Invalid credentials",
                examples=[
                    OpenApiExample(
                        'Invalid Credentials',
                        value={
                            'non_field_errors': ['Unable to log in with provided credentials.']
                        }
                    )
                ]
            )
        },
        examples=[
            OpenApiExample(
                'Login Request',
                value={
                    'email': 'user@example.com',
                    'password': 'SecurePass123!'
                },
                request_only=True
            )
        ],
        tags=['Authentication']
    )
    def post(self, request):
        """Authenticate user and return token."""
        serializer = LoginSerializer(
            data=request.data,
            context={'request': request}
        )
        
        if serializer.is_valid():
            user = serializer.validated_data['user']
            token, _ = Token.objects.get_or_create(user=user)
            
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(APIView):
    """User logout endpoint."""
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Logout user",
        description="Invalidate user's authentication token. Requires valid token in Authorization header.",
        request=None,
        responses={
            200: OpenApiResponse(
                description="Successfully logged out",
                examples=[
                    OpenApiExample(
                        'Success Response',
                        value={
                            'message': 'Successfully logged out.'
                        }
                    )
                ]
            ),
            401: OpenApiResponse(
                description="Authentication required",
                examples=[
                    OpenApiExample(
                        'Unauthorized',
                        value={
                            'detail': 'Authentication credentials were not provided.'
                        }
                    )
                ]
            )
        },
        tags=['Authentication']
    )
    def _logout(self, request):
        """Logout user by deleting auth token."""
        try:
            request.user.auth_token.delete()
        except Token.DoesNotExist:
            pass
        
        return Response({
            'message': 'Successfully logged out.'
        }, status=status.HTTP_200_OK)
        
    def post(self, request):
        return self._logout(request)