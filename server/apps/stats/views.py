"""管理员后台统计接口"""
from datetime import datetime, timedelta
from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response


class DashboardView(APIView):
    """GET /api/stats/dashboard —— 首页数据总览"""

    def get(self, request):
        if not request.user.is_admin:
            return Response({"msg": "无权限"}, status=403)

        with connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM user WHERE role=0")
            student_cnt = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM dish WHERE is_active=1")
            dish_cnt = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM recommendation WHERE created_at>=%s",
                        [datetime.now() - timedelta(days=1)])
            rec_24h = cur.fetchone()[0]

            cur.execute("""
                SELECT d.name, COUNT(*) c
                FROM meal_history mh JOIN dish d ON d.id=mh.dish_id
                WHERE mh.eaten_at>=%s
                GROUP BY d.name ORDER BY c DESC LIMIT 5
            """, [datetime.now() - timedelta(days=7)])
            top_dishes = [{"name": r[0], "count": r[1]} for r in cur.fetchall()]

            # 最近 7 天推荐量折线
            cur.execute("""
                SELECT DATE(created_at) d, COUNT(*) c
                FROM recommendation
                WHERE created_at>=%s
                GROUP BY DATE(created_at) ORDER BY d
            """, [datetime.now() - timedelta(days=7)])
            trend = [{"date": str(r[0]), "count": r[1]} for r in cur.fetchall()]

        return Response({
            "student_cnt": student_cnt,
            "dish_cnt":    dish_cnt,
            "rec_24h":     rec_24h,
            "top_dishes":  top_dishes,
            "trend":       trend,
        })