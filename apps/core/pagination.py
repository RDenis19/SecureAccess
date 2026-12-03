from django.core.paginator import Paginator

TABLE_PAGE_SIZE = 10


def table_page(rows, number=None):
    return Paginator(rows, TABLE_PAGE_SIZE).get_page(number)
