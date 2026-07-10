"""用户相关视图：登录、注册、资料读写"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from .models import User
from .auth import make_token
from .serializers import RegisterSerializer, LoginSerializer, ProfileSerializer


class RegisterView(APIView):
    """学生自助注册 —— 使用 RegisterSerializer 做字段校验"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            # 拼字段级错误为可读消息
            field_msgs = []
            for field, errs in serializer.errors.items():
                err_text = "; ".join(str(e) for e in errs)
                field_msgs.append(f"「{field}」{err_text}")
            msg = "注册失败：" + "；".join(field_msgs)
            return Response(
                {"msg": msg, "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = serializer.validated_data
        u = User(
            username=data["username"],
            nickname=data.get("nickname"),
            role=User.ROLE_STUDENT,
            gender=data.get("gender", 0),
            height_cm=data.get("height_cm"),
            weight_kg=data.get("weight_kg"),
            allergy=data.get("allergy"),
            taste_prefer=data.get("taste_prefer"),
            health_goal=data.get("health_goal"),
        )
        u.set_password(data["password"])
        u.save()
        return Response({"msg": "ok", "id": u.id}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """登录，返回 JWT —— 使用 LoginSerializer 做字段校验"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"msg": "请输入账号和密码", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = serializer.validated_data
        u = User.objects.filter(username=data["username"]).first()
        if not u or not u.check_password(data["password"]):
            return Response({"msg": "账号或密码错误"}, status=400)
        return Response({
            "token": make_token(u),
            "user": {"id": u.id, "nickname": u.nickname, "role": u.role},
        })


class ProfileView(APIView):
    """当前用户资料读/更新 —— 使用 ProfileSerializer 做字段校验"""

    def get(self, request):
        u = request.user
        return Response({
            "id": u.id, "username": u.username, "nickname": u.nickname,
            "role": u.role, "gender": u.gender,
            "height_cm": u.height_cm, "weight_kg": float(u.weight_kg or 0),
            "allergy": u.allergy, "taste_prefer": u.taste_prefer,
            "health_goal": u.health_goal,
        })

    def put(self, request):
        serializer = ProfileSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(
                {"msg": "字段校验失败", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        u = request.user
        for field, value in serializer.validated_data.items():
            setattr(u, field, value)
        u.save()
        return Response({"msg": "ok"})