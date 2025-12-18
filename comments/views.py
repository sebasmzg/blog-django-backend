from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter
from rest_framework.mixins import ListModelMixin, CreateModelMixin
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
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
        summary="List comments (generic)",
        description="""
        Administrative endpoint to list comments.

        Notes:
        - Intended for moderation or admin use
        - Prefer `/api/posts/{post_id}/comments/` for post-specific access
        """,
        parameters=[
            OpenApiParameter("post", int, required=False),
            OpenApiParameter("user", int, required=False),
            OpenApiParameter("page", int, required=False),
        ]
    ),
    create=extend_schema(
        summary="Create a comment (generic)",
        description="""
       Generic comment creation endpoint.

        Recommended usage:
        Use `/api/posts/{post_id}/comments/` instead.
        """,
        request=CommentSerializer,
        responses={
            201: CommentSerializer,
            401: OpenApiResponse(description="Authentication required"),
            404: OpenApiResponse(description="Post not found or access denied"),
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
            404: OpenApiResponse(description="Comment not found"),
        },
    ),
)
class CommentViewSet(viewsets.ModelViewSet):
    """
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

        post_id = request.data.get("post")
        post = self._get_post_or_404(post_id)

        serializer.save(user=request.user, post=post)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

        # try:
        #     post = Post.objects.get(pk=post_id)
        # except Post.DoesNotExist:
        #     return Response(
        #         {"detail": "Post not found."},
        #         status=status.HTTP_404_NOT_FOUND,
        #     )

        # if not post.can_read(request.user):
        #     return Response(
        #         {"detail": "Post not found."},
        #         status=status.HTTP_404_NOT_FOUND,
        #     )

        # serializer.save(user=request.user, post=post)

        # return Response(
        #     serializer.data,
        #     status=status.HTTP_201_CREATED,
        #     headers=self.get_success_headers(serializer.data),
        # )

    def _get_post_or_404(self, post_id):
        try:
            post = Post.objects.get(pk=post_id)
        except Post.DoesNotExist:
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not post.can_read(self.request.user):
            return Response(
                {"detail": "Post not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return post

    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()

        if not request.user.is_superuser and instance.user != request.user:
            raise NotFound("Comment not found.")

        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostCommentViewSet(
    ListModelMixin,
    CreateModelMixin,
    viewsets.GenericViewSet,
):
    """
    - GET  /api/posts/{post_id}/comments/
    - POST /api/posts/{post_id}/comments/
    """

    serializer_class = CommentSerializer
    pagination_class = CommentPagination
    permission_classes = [CanViewComment]
    
    def get_permissions(self):
        if self.action == "create":
            permission_classes = [CanCommentOnPost]
        else:
            permission_classes = [CanViewComment]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        post_id = self.kwargs["post_id"]
        return Comment.objects.filter(post_id=post_id)

    @extend_schema(
        summary="List comments for a post",
        responses={
            200: CommentSerializer(many=True),
            404: OpenApiResponse(description="Post not found or access denied"),
        },
    )
    def list(self, request, post_id=None):        
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Create a comment on a post",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                },
                "required": ["content"],
            }
        },
        responses={
                201: CommentSerializer,
                401: OpenApiResponse(description="Authentication required"),
                404: OpenApiResponse(description="Post not found or access denied"),
            },
        )
    def create(self, request, post_id=None):
        post = self._get_post_or_404(post_id)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(user=request.user, post=post)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def _get_post_or_404(self, post_id):
        try:
            post = Post.objects.get(pk=post_id)
        except Post.DoesNotExist:
            raise NotFound("Post not found.")

        if not post.can_read(self.request.user):
            raise NotFound("Post not found.")

        return post
