from django.urls import path, include
from rest_framework.routers import DefaultRouter
from comments.views import PostCommentViewSet, CommentViewSet

router = DefaultRouter()
router.register(r"comments", CommentViewSet, basename="comment")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "posts/<int:post_id>/comments/",
        PostCommentViewSet.as_view({"get": "list", "post": "create"}),
        name="post-comments",
    ),
]
