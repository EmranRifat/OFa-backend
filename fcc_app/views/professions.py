from math import ceil
from django.core.paginator import Paginator, EmptyPage
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from ..models import ProfessionType, ProfessionSubType
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage

def paginate_queryset(queryset, page, page_size):
    paginator = Paginator(queryset, page_size)
    try:
        paginated_page = paginator.page(page)
    except EmptyPage:
        paginated_page = []
    return paginated_page, paginator.num_pages, paginator.count

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def profession_type_list(request):
#     page = int(request.GET.get('page', 1))
#     page_size = int(request.GET.get('page_size', 100))
#     search = request.GET.get('search', '').strip()

#     queryset = ProfessionType.objects.filter(is_deleted=False)

#     if search:
#         queryset = queryset.filter(
#             Q(name__icontains=search) |
#             Q(slug__icontains=search) |
#             Q(description__icontains=search)
#         )

#     if not queryset.exists():
#         response = {
#             "status": "success",
#             "status_code": 200,
#             "message": "No profession types found",
#             "data": [],
#             "page": page,
#             "page_size": page_size,
#             "total_page": 0,
#             "total_records": 0,
#         }
#         return JsonResponse(response, status=200)

#     queryset = queryset.order_by('name')
#     paginated_page, total_pages, total_records = paginate_queryset(queryset, page, page_size)

#     data = []
#     for obj in paginated_page:
#         sub_types = obj.profession_sub_types.filter(is_deleted=False)
#         sub_types_data = [
#             {
#                 "sub_type_id": sub.id,
#                 "sub_name": sub.name,
#                 # "sub_slug": sub.slug,
#             }
#             for sub in sub_types
#         ]
#         data.append({
#             "profession_type_id": obj.id,
#             "profession_type_name": obj.name,
#             # "profession_type_slug": obj.slug,
#             "profession_type_description": obj.description,
#             "sub_types": sub_types_data,
#         })

#     response = {
#         "status": "success",
#         "status_code": 200,
#         "message": "Profession types fetched successfully",
#         "page": page,
#         "page_size": page_size,
#         "total_page": total_pages,
#         "total_records": total_records,
#         "data": data,
#     }
#     return JsonResponse(response, status=200)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profession_type_list(request):
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 10))
    search = request.GET.get('search', '').strip()

    queryset = ProfessionType.objects.filter(is_deleted=False)

    if not queryset.exists():
        response = {
            "status": "success",
            "status_code": 200,
            "message": "No profession types found",
            "data": [],
            "page": page,
            "page_size": page_size,
            "total_page": 0,
            "total_records": 0,
        }
        return JsonResponse(response, status=200)
    
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) |
            Q(slug__icontains=search) |
            Q(description__icontains=search)
        )

    queryset = queryset.order_by('name')

    paginated_page, total_pages, total_records = paginate_queryset(queryset, page, page_size)

    data = [
        {
            "id": obj.id,
            "name": obj.name,
            "slug": obj.slug,
            "description": obj.description,
        }
        for obj in paginated_page
    ]

    response = {
        "status": "success",
        "status_code": 200,
        "message": "Profession types fetched successfully",
        "page": page,
        "page_size": page_size,
        "total_page": total_pages,
        "total_records": total_records,
        "data": data,

    }
    return JsonResponse(response, status=200)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profession_sub_type_list(request):
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 10))
    profession_type_id = request.GET.get('profession_type_id')
    search = request.GET.get('search', '').strip()

    queryset = ProfessionSubType.objects.filter(is_deleted=False)

    if profession_type_id:
        queryset = queryset.filter(profession_type_id=profession_type_id)

    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) |
            Q(slug__icontains=search) |
            Q(profession_type__name__icontains=search)
        )

    queryset = queryset.order_by('name')

    paginated_page, total_pages, total_records = paginate_queryset(queryset, page, page_size)

    data = [
        {
            "sub_type_id": obj.id,
            "sub_type_name": obj.name,
            "sub_type_slug": obj.slug,
            "profession_type_id": obj.profession_type.id,
            "profession_type_name": obj.profession_type.name,

        }
        for obj in paginated_page
    ]

    response = {
        "status": "success",
        "status_code": 200,
        "message": "Profession subtypes fetched successfully",
        "page": page,
        "page_size": page_size,
        "total_page": total_pages,
        "total_records": total_records,
        "data": data,
    }
    return JsonResponse(response, status=200)