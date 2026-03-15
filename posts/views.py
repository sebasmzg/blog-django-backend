from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from django.db.models import Q, Exists, OuterRef, Value, BooleanField
from posts.models import Post
from posts.serializers import PostSerializer
from posts.permissions import CanEditPost, CanReadPost
from likes.models import Like
from likes.schema import (
    like_created_response,
    like_deleted_response,
    not_found_response,
)


class PostPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


class PostViewSet(viewsets.ModelViewSet):
    """
    Provides CRUD operations for blog posts with appropriate permissions and pagination.
    Inclides permission-based visibility and a like/unlike toggle action.
    """

    serializer_class = PostSerializer
    pagination_class = PostPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at", "updated_at"]
    ordering = ["-created_at"]

    def get_permissions(self):
        """
        - Create: Requires authentication
        - List/Retrieve: use CanReadPost
        - Update/Delete: use CanEditPost
        """
        if self.action == "create":
            permission_classes = [CanEditPost]
        elif self.action in ["retrieve", "list"]:
            permission_classes = [CanReadPost]
        else:
            permission_classes = [CanEditPost]

        return [permission() for permission in permission_classes]

    def get_queryset(self):
        """
        - Superusers see all posts
        - Authenticated users: See public, authenticated, team (if in team), and their own posts
        - Unauthenticated users: See only public posts

        Filtering by author is supported via ?author=<user_id>
        
        Annotates each post with `is_liked` to indicate if the current user has liked it.
        """
        user = self.request.user
        queryset = Post.objects.all()

        author_id = self.request.query_params.get("author")
        if author_id:
            queryset = queryset.filter(author__id=author_id)

        # Apply permission filters
        if user.is_superuser:
            queryset = queryset
        elif user.is_authenticated:
            user_team = user.team
            is_default_team = user.team and user_team.name == "Default"

            if is_default_team:
                queryset = queryset.filter(
                    Q(read_permission="public")
                    | Q(read_permission="authenticated")
                    | Q(read_permission="author", author=user)
                )
            else:
                queryset = queryset.filter(
                    Q(read_permission="public")
                    | Q(read_permission="authenticated")
                    | Q(read_permission="team", team=user_team)
                    | Q(read_permission="author", author=user)
                )
        else:
            queryset = queryset.filter(read_permission="public")

        # Annotate with is_liked for authenticated users
        if user.is_authenticated:
            queryset = queryset.annotate(
                is_liked=Exists(
                    Like.objects.filter(
                        post=OuterRef('pk'),
                        user=user
                    )
                )
            )
        else:
            # For anonymous users, is_liked is always False
            queryset = queryset.annotate(
                is_liked=Value(False, output_field=BooleanField())
            )

        return queryset.order_by("-created_at")
        
    @extend_schema(
        summary="Like or unlike a post",
        description=(
            "Toggle a like on a post.\n\n"
            "**Behavior:**\n"
            "- If the user has not liked the post, a like is created.\n"
            "- If the user has already liked the post, the like is removed.\n\n"
            "**Requirements:**\n"
            "- User must be authenticated\n"
            "- User must have read access to the post\n\n"
            "**Side effects:**\n"
            "- Updates the `likes_count` field on the post"
        ),
        responses={
            201: like_created_response,
            200: like_deleted_response,
            404: not_found_response,
        },
        tags=["Posts"],
    )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated],
        url_path="like",
    )
    def toggle_like(self, request, pk=None):
        user = request.user

        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not post.can_read(user):
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        like = Like.objects.filter(user=user, post=post).first()

        if like:
            like.delete()
            post.refresh_from_db()

            return Response(
                {
                    "message": "Post unliked successfully",
                    "liked": False,
                    "likes_count": post.likes_count,
                },
                status=status.HTTP_200_OK,
            )

        Like.objects.create(user=user, post=post)
        post.refresh_from_db()

        return Response(
            {
                "message": "Post liked successfully",
                "liked": True,
                "likes_count": post.likes_count,
            },
            status=status.HTTP_201_CREATED,
        )
