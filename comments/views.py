from rest_framework import viewsets, status
from rest_framework.response import Response
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiResponse,
)
from .pagination import CommentPagination
from .models import Comment
from .serializers import CommentSerializer
from .permissions import CanDeleteComment, CanViewComment, CanCommentOnPost
from posts.models import Post

@extend_schema_view(
    list=extend_schema(
        summary="List comments",
        description="""
        Returns a paginated list of comments.

        Access rules:
        - Users can only see comments on posts they have view access to
        - Supports filtering by post and user

        Pagination:
        - Page size: 10
        - Includes total count and navigation links
        """,
        parameters=[
            OpenApiParameter(
                name="post",
                type=int,
                required=False,
                description="Filter comments by post ID",
            ),
            OpenApiParameter(
                name="user",
                type=int,
                required=False,
                description="Filter comments by user ID",
            ),
            OpenApiParameter(
                name="page",
                type=int,
                required=False,
                description="Page number",
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=CommentSerializer(many=True),
                description="Paginated list of comments",
            )
        },
    ),
    create=extend_schema(
        summary="Create a comment",
        description="""
        Create a comment on a blog post.

        Requirements:
        - User must be authenticated
        - User must have view access to the post

        Notes:
        - Anonymous users cannot comment
        - Returns 404 if the post does not exist or user has no access
        """,
        request=CommentSerializer,
        responses={
            201: CommentSerializer,
            401: OpenApiResponse(description="Authentication required"),
            404: OpenApiResponse(description="Post not found or access denied"),
        },
    ),
    retrieve=extend_schema(
        summary="Retrieve a comment",
        description="""
        Retrieve a single comment.

        Access:
        - User must have view access to the related post
        """,
        responses={
            200: CommentSerializer,
            404: OpenApiResponse(description="Comment not found"),
        },
    ),
    destroy=extend_schema(
        summary="Delete a comment",
        description="""
        Delete a comment.

        Permissions:
        - Comment owner
        - Superuser
        """,
        responses={
            204: OpenApiResponse(description="Comment deleted"),
            403: OpenApiResponse(description="Not allowed to delete this comment"),
            404: OpenApiResponse(description="Comment not found"),
        },
    ),
)
class CommentViewSet(viewsets.ModelViewSet):
    """
    Endpoints:
    - GET    /api/comments/        List comments
    - POST   /api/comments/        Create comment
    - GET    /api/comments/{id}/   Retrieve comment
    - DELETE /api/comments/{id}/   Delete comment

    Pagination: 10 comments per page
    """

    serializer_class = CommentSerializer
    pagination_class = CommentPagination
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["post", "user"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.action == "create":
            permission_classes = [CanCommentOnPost]
        elif self.action == "destroy":
            permission_classes = [CanDeleteComment]
        else:
            permission_classes = [CanViewComment]

        return [permission() for permission in permission_classes]

    def get_queryset(self):

        user = self.request.user

        if user.is_superuser:
            return Comment.objects.all().select_related(
                "user", "post", "post__author", "post__author__team"
            )

        if user.is_authenticated:
            queryset = Comment.objects.filter(
                Q(post__read_permission="public")
                | Q(post__read_permission="authenticated")
                | Q(post__read_permission="team", post__author__team=user.team)
                | Q(post__read_permission="author", post__author=user)
            ).select_related("user", "post", "post__author", "post__author__team")
        else:
            queryset = Comment.objects.filter(
                post__read_permission="public"
            ).select_related("user", "post", "post__author")

        return queryset.distinct()

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        post_id = request.data.get("post") or request.data.get("post_id")

        try:
            post = Post.objects.get(pk=post_id)
        except Post.DoesNotExist:
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not post.can_read(request.user):
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer.save(user=request.user, post=post)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=self.get_success_headers(serializer.data),
        )

    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()

        if not request.user.is_superuser and instance.user != request.user:
            return Response(
                {"error": "You do not have permission to delete this comment."},
                status=status.HTTP_403_FORBIDDEN,
            )

        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
