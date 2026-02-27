from django_filters import OrderingFilter
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.exceptions import NotFound
from rest_framework.mixins import ListModelMixin
from django.db.models import Q
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiResponse,
)
from likes.pagination import LikePagination
from likes.models import Like
from likes.serializers import LikeSerializer
from posts.models import Post


@extend_schema_view(
    list=extend_schema(
        summary="List likes (generic)",
        description=(
            "Administrative endpoint to list all likes.\n\n"
            "**Filtering:**\n"
            "- `?post=<post_id>` → Likes for a specific post\n"
            "- `?user=<user_id>` → Likes created by a specific user\n\n"
            "**Access control:**\n"
            "- Only likes on posts the user can read are returned\n"
            "- Superusers can see all likes\n\n"
            "**Notes:**\n"
            "- Prefer `/api/posts/{post_id}/likes/` for post-specific access"
        ),
        parameters=[
            OpenApiParameter(
                name="post",
                description="Filter likes by post ID",
                required=False,
                type=int,
            ),
            OpenApiParameter(
                name="user",
                description="Filter likes by user ID",
                required=False,
                type=int,
            ),
            OpenApiParameter(
                name="page",
                description="Page number (pagination)",
                required=False,
                type=int,
            ),
        ],
        tags=["Likes"],
    ),
    retrieve=extend_schema(
        summary="Retrieve a like",
        description="Retrieve a single like by ID.",
        tags=["Likes"],
    ),
)
class LikeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Like API (generic).

    Allows retrieving likes for posts the user has read access to.
    Supports filtering and pagination (20 per page).

    Prefer `/api/posts/{post_id}/likes/` for post-specific access.
    """

    serializer_class = LikeSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = LikePagination

    def get_queryset(self):
        user = self.request.user
        qs = Like.objects.select_related(
            "user", "post", "post__author", "post__author__team"
        )

        post_id = self.request.query_params.get("post")
        user_id = self.request.query_params.get("user")

        if post_id:
            qs = qs.filter(post_id=post_id)
        if user_id:
            qs = qs.filter(user_id=user_id)

        if user.is_superuser:
            return qs

        if user.is_authenticated:
            qs = qs.filter(
                Q(post__read_permission="public")
                | Q(post__read_permission="authenticated")
                | Q(post__read_permission="team", post__author__team=user.team)
                | Q(post__read_permission="author", post__author=user)
            )
        else:
            qs = qs.filter(post__read_permission="public")

        return qs.distinct()


class PostLikeViewSet(ListModelMixin, viewsets.GenericViewSet):
    """
    Post-specific likes endpoint.

    - GET /api/posts/{post_id}/likes/ → List likes for a post
    """

    serializer_class = LikeSerializer
    pagination_class = LikePagination
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    filter_backends = [OrderingFilter]
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        post_id = self.kwargs["post_id"]
        return Like.objects.filter(post_id=post_id).select_related("user", "post")

    @extend_schema(
        summary="List likes for a post",
        description=(
            "Retrieve a paginated list of likes for a specific post.\n\n"
            "**Access control:**\n"
            "- User must have read access to the post\n"
            "- Returns 404 if the post does not exist or the user cannot read it\n\n"
            "**Pagination:**\n"
            "- 15 likes per page"
        ),
        parameters=[
            OpenApiParameter(
                name="post_id",
                description="ID of the post",
                required=True,
                type=int,
                location=OpenApiParameter.PATH,
            ),
            OpenApiParameter(
                name="page",
                description="Page number (pagination)",
                required=False,
                type=int,
            ),
        ],
        responses={
            200: LikeSerializer(many=True),
            404: OpenApiResponse(description="Post not found or access denied"),
        },
        tags=["Likes"],
    )
    def list(self, request, post_id=None):
        post = self._get_post_or_404(post_id)

        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def _get_post_or_404(self, post_id):
        try:
            post = Post.objects.get(pk=post_id)
        except Post.DoesNotExist:
            raise NotFound("Post not found.")

        if not post.can_read(self.request.user):
            raise NotFound("Post not found.")

        return post
