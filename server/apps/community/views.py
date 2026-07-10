"""
社区视图 —— 帖子 CRUD、评论、点赞
"""
import os
import uuid
from rest_framework import viewsets, status, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.conf import settings
from .models import Post, Comment, PostLike
from .serializers import PostSerializer, CommentSerializer


class PostViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """
    帖子接口：
    - GET    /posts/          列表（分页）
    - POST   /posts/          发帖
    - GET    /posts/{id}/     帖子详情
    - DELETE /posts/{id}/     删除自己的帖子
    - POST   /posts/{id}/like/   点赞/取消点赞（toggle）
    - GET    /posts/{id}/comments/  获取帖子评论
    - POST   /posts/{id}/comments/  发表评论
    """
    queryset = Post.objects.select_related('user').all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def perform_create(self, serializer):
        image_file = self.request.FILES.get('image_file')
        image_path = None
        if image_file:
            image_path = self._save_image(image_file)
        serializer.save(user=self.request.user, image=image_path)

    def _save_image(self, file):
        """保存上传图片到 media/posts/ 目录，返回相对路径"""
        media_root = os.path.join(settings.BASE_DIR, 'media', 'posts')
        os.makedirs(media_root, exist_ok=True)
        ext = os.path.splitext(file.name)[1] or '.jpg'
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(media_root, filename)
        with open(filepath, 'wb+') as f:
            for chunk in file.chunks():
                f.write(chunk)
        return f"posts/{filename}"

    def destroy(self, request, *args, **kwargs):
        """只能删除自己的帖子"""
        post = self.get_object()
        if post.user_id != request.user.id:
            return Response(
                {'detail': '只能删除自己的帖子'},
                status=status.HTTP_403_FORBIDDEN,
            )
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """点赞 / 取消点赞（toggle）"""
        post = self.get_object()
        existing = PostLike.objects.filter(post=post, user=request.user).first()
        if existing:
            existing.delete()
            liked = False
        else:
            PostLike.objects.create(post=post, user=request.user)
            liked = True
        return Response({
            'liked': liked,
            'like_count': post.likes.count(),
        })

    @action(detail=True, methods=['get', 'post'])
    def comments(self, request, pk=None):
        """获取评论列表 / 发表评论"""
        post = self.get_object()

        if request.method == 'GET':
            comments = post.comments.select_related('user').all()
            serializer = CommentSerializer(comments, many=True)
            return Response(serializer.data)

        # POST — 发表评论
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(post=post, user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
