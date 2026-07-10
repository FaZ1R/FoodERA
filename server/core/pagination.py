"""
自定义分页：允许客户端通过 ?page_size=N 覆盖默认分页大小（最大 1000）
"""
from rest_framework.pagination import PageNumberPagination


class FlexiblePageNumberPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 1000
