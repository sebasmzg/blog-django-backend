from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q
from posts.models import Post
from posts.serializers import PostSerializer
from posts.permissions import CanEditPost, CanReadPost
from likes.models import Like


class PostPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


class PostViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Post CRUD operations.

    Endpoints:
    - GET    /api/posts/         - List posts (filtered by permissions)
    - POST   /api/posts/         - Create post (authenticated only)
    - GET    /api/posts/id/    - Retrieve post detail
    - PUT    /api/posts/id/    - Full update post
    - PATCH  /api/posts/id/    - Partial update post
    - DELETE /api/posts/id/    - Delete post

    Filtering:
    - ?author=<user_id>  - Filter posts by author

    Permissions:
    - Read: Based on post's read_permission field
    - Write: Based on post's write_permission field
    - Superusers bypass all permission checks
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
        """
        user = self.request.user
        queryset = Post.objects.all()

        author_id = self.request.query_params.get("author")
        if author_id:
            queryset = queryset.filter(author__id=author_id)

        if user.is_superuser:
            return queryset.order_by("-created_at")

        if user.is_authenticated:
            user_team = user.team
            is_default_team = user.team and user_team.name == "Default"

            if is_default_team:
                queryset = queryset.filter(
                    Q(read_permission="public")
                    | Q(read_permission="authenticated")
                    | Q(author=user)
                )
            else:
                queryset = queryset.filter(
                    Q(read_permission="public")
                    | Q(read_permission="authenticated")
                    | Q(read_permission="team", author__team=user_team)
                    | Q(author=user)
                )
        else:
            queryset = queryset.filter(read_permission="public")

        return queryset.order_by("-created_at")

    def get_object(self):
        """
        Returns the post instance ensuring object-level permissions are checked.

        Override to return 404 if no permission instead of 403.
        """
        obj = super().get_object()
        return obj

    def perform_create(self, serializer):
        """
        Create a new post with the authenticated user as author.
        """
        serializer.save(author=self.request.user)

    def perform_update(self, serializer):
        """
        Update an existing post.
        """
        serializer.save()

    def perform_destroy(self, instance):
        """
        Delete a post instance.
        """
        instance.delete()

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
