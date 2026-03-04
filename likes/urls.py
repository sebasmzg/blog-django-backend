from django.urls import path, include
from rest_framework.routers import DefaultRouter
from likes.views import LikeViewSet, PostLikeViewSet

router = DefaultRouter()
router.register(r'likes', LikeViewSet, basename='like')

urlpatterns = [
    path('', include(router.urls)),
    path(
        'posts/<int:post_id>/likes/',
        PostLikeViewSet.as_view({'get': 'list'}),
        name='post-likes',
    ),
]
