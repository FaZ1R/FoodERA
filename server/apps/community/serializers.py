from rest_framework import serializers
from .models import Post, Comment, PostLike
from apps.users.models import User


class AuthorField(serializers.Serializer):
    """精简的作者信息"""
    id = serializers.IntegerField()
    nickname = serializers.CharField()


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorField(source='user', read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'post', 'author', 'content', 'created_at']
        read_only_fields = ['id', 'post', 'author', 'created_at']

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret['author'] = {
            'id': instance.user.id,
            'nickname': instance.user.nickname or instance.user.username,
        }
        return ret


class PostSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    image = serializers.CharField(required=False, allow_blank=True, max_length=500)

    class Meta:
        model = Post
        fields = [
            'id', 'author', 'title', 'content', 'image',
            'like_count', 'comment_count', 'is_liked',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'author', 'like_count', 'comment_count', 'is_liked', 'created_at', 'updated_at']

    def get_author(self, obj):
        u = obj.user
        return {'id': u.id, 'nickname': u.nickname or u.username}

    def get_like_count(self, obj):
        return obj.likes.count()

    def get_comment_count(self, obj):
        return obj.comments.count()

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        return PostLike.objects.filter(post=obj, user=request.user).exists()
