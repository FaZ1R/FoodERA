"""
社区模块 —— 帖子、评论、点赞
"""
from django.db import models


class Post(models.Model):
    """社区帖子"""
    id         = models.BigAutoField(primary_key=True)
    user       = models.ForeignKey(
        'users.User', on_delete=models.CASCADE, db_column='user_id',
        related_name='posts'
    )
    title      = models.CharField(max_length=200, verbose_name="标题")
    content    = models.TextField(verbose_name="正文")
    image      = models.CharField(max_length=500, null=True, blank=True, verbose_name="配图路径")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "community_post"
        managed  = False
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Comment(models.Model):
    """帖子评论"""
    id         = models.BigAutoField(primary_key=True)
    post       = models.ForeignKey(
        Post, on_delete=models.CASCADE, db_column='post_id',
        related_name='comments'
    )
    user       = models.ForeignKey(
        'users.User', on_delete=models.CASCADE, db_column='user_id',
        related_name='comments'
    )
    content    = models.TextField(verbose_name="评论内容")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_comment"
        managed  = False
        ordering = ['created_at']

    def __str__(self):
        return f'Comment by {self.user_id} on {self.post_id}'


class PostLike(models.Model):
    """帖子点赞（user+post 联合唯一）"""
    id         = models.BigAutoField(primary_key=True)
    post       = models.ForeignKey(
        Post, on_delete=models.CASCADE, db_column='post_id',
        related_name='likes'
    )
    user       = models.ForeignKey(
        'users.User', on_delete=models.CASCADE, db_column='user_id',
        related_name='post_likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "community_post_like"
        managed  = False
        unique_together = [('user', 'post')]
