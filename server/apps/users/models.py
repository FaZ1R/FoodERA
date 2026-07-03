"""
用户模块 —— 学生与管理员共用一张表，用 role 区分
"""
from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class User(models.Model):
    """用户表 ORM 映射，对应 `user`"""

    ROLE_STUDENT = 0
    ROLE_ADMIN   = 1

    id           = models.BigAutoField(primary_key=True)
    username     = models.CharField(max_length=64, unique=True, verbose_name="学号/账号")
    password     = models.CharField(max_length=128, verbose_name="密码哈希")
    nickname     = models.CharField(max_length=64, null=True, blank=True)
    role         = models.SmallIntegerField(default=ROLE_STUDENT)
    gender       = models.SmallIntegerField(default=0)
    height_cm    = models.SmallIntegerField(null=True, blank=True)
    weight_kg    = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    allergy      = models.CharField(max_length=255, null=True, blank=True)
    taste_prefer = models.CharField(max_length=255, null=True, blank=True)
    health_goal  = models.CharField(max_length=64, null=True, blank=True)
    is_active    = models.SmallIntegerField(default=1)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user"
        managed  = False        # 表用 SQL 建，Django 不接管迁移

    # ---------- 密码工具 ----------
    def set_password(self, raw: str) -> None:
        """设置密码（PBKDF2 哈希）"""
        self.password = make_password(raw)

    def check_password(self, raw: str) -> bool:
        """校验密码"""
        return check_password(raw, self.password)

    @property
    def is_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN

    # DRF IsAuthenticated 需要的属性
    @property
    def is_authenticated(self) -> bool:
        return True

    def __str__(self):
        return self.nickname or self.username

    @property
    def is_anonymous(self) -> bool:
        return False
