from datetime import timedelta
from django.utils import timezone
import math
from django.http                import JsonResponse
from django.db.models           import Q
from django.core.paginator      import Paginator
from fcc_app.serializers.user_list import BatchNumberSerializer, HouseDetailsSerializer , AwaitingOnboardingUserSerializer
from users.models               import InviteLog, User, UserRole 
from fcc_app.models             import FCCDetails, FCCHouseNames, PersonalDetails, Education, Profession, Images
from rest_framework.decorators  import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.views       import APIView
from rest_framework.response    import Response
from rest_framework             import status
from rest_framework.pagination  import PageNumberPagination
from django.db.models           import F, Value, CharField , IntegerField
from django.db.models.functions import Concat, Cast

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_users(request):

    # Default page size is 10 if not provided
    page_size    = int(request.GET.get('page_size', 10))
    page_number  = int(request.GET.get('page', 1))
    search_term  = request.GET.get('search', '')
    batch_number = request.GET.get('batch_number', '')
    house_name   = request.GET.get('house', '')
    profession = request.GET.get('profession', '').strip()
    profession_subtype = request.GET.get('profession_subtype', '').strip()
    location = request.GET.get('location', '').strip()
    blood_group = request.GET.get('blood_group', '').strip()    
        
    if not batch_number and not house_name:
        user_query = User.objects.exclude(is_superuser=True).annotate(
            cadet_number_as_int=Cast(F('cadet_number'), output_field=IntegerField()),  # Cast cadet_number to Integer
            batch_cadet=Concat(
                Cast(F('batch_number'), output_field=CharField()),
                Value(' '),
                F('cadet_number')
            )
        ).order_by('batch_number', 'cadet_number_as_int')  # Order by batch_number, then numeric cadet_number

    elif batch_number and not house_name:
        user_query = User.objects.exclude(is_superuser=True).filter(batch_number=batch_number).annotate(
            cadet_number_as_int=Cast(F('cadet_number'), output_field=IntegerField()),  # Cast cadet_number to Integer
            batch_cadet=Concat(
                Cast(F('batch_number'), output_field=CharField()),
                Value(' '),
                F('cadet_number')
            )
        ).order_by('batch_number', 'cadet_number_as_int')  # Ensure ordering by numeric cadet_number

    elif not batch_number and house_name:
        user_query_for_house = User.objects.exclude(is_superuser=True).annotate(
            cadet_number_as_int=Cast(F('cadet_number'), output_field=IntegerField()),  # Cast cadet_number to Integer
            batch_cadet=Concat(
                Cast(F('batch_number'), output_field=CharField()),
                Value(' '),
                F('cadet_number')
            )
        )
        user_ids = FCCDetails.objects.filter(house__icontains=house_name).values_list('user', flat=True)
        user_query = user_query_for_house.filter(id__in=user_ids).order_by('batch_number', 'cadet_number_as_int')  # Ensure ordering

    elif batch_number and house_name:
        user_query = User.objects.exclude(is_superuser=True).filter(batch_number=batch_number).annotate(
            cadet_number_as_int=Cast(F('cadet_number'), output_field=IntegerField()),  # Cast cadet_number to Integer
            batch_cadet=Concat(
                Cast(F('batch_number'), output_field=CharField()),
                Value(' '),
                F('cadet_number')
            )
        )
        user_ids = FCCDetails.objects.filter(house__icontains=house_name).values_list('user', flat=True)
        user_query = user_query.filter(id__in=user_ids).order_by('batch_number', 'cadet_number_as_int')  # Order by numeric cadet_number

    # if name:
    #     user_query = user_query.filter(
    #         Q(cadet_name__icontains=name) |
    #         Q(fcc_details__cadet_name__icontains=name) |
    #         Q(personaldetails__full_name__icontains=name)
    #     )
    
    # Handle profession and profession_subtype filtering with proper logic
    if profession and profession_subtype:
        # When both profession and profession_subtype are provided, filter for that specific subtype under that profession
        user_query = user_query.filter(
            (
                Q(
                  profession__profession_subtype__name__icontains=profession_subtype,
                  profession__current=True, profession__is_deleted=False)
            ) 
            # Q(
            #   nextgendetails__profession_subtype__name__icontains=profession_subtype,
            #   nextgendetails__is_deleted=False) |
            # Q(
            #   maritaldetails__profession_subtype__name__icontains=profession_subtype)
        )
    elif profession and not profession_subtype:
        # When only profession is provided, show all users with that profession (any subtype)
        user_query = user_query.filter(
            (
                Q(profession__profession_type__name__icontains=profession, profession__current=True, profession__is_deleted=False)
            )           # Q(nextgendetails__profession_type__name__icontains=profession, nextgendetails__is_deleted=False) |
            # Q(maritaldetails__profession_type__name__icontains=profession)

        )
    elif profession_subtype and not profession:
        # When only profession_subtype is provided, show all users with that subtype (any profession)
        user_query = user_query.filter(
            Q(profession__profession_subtype__name__icontains=profession_subtype, profession__current=True, profession__is_deleted=False) 
            # Q(nextgendetails__profession_subtype__name__icontains=profession_subtype, nextgendetails__is_deleted=False) |
            # Q(maritaldetails__profession_subtype__name__icontains=profession_subtype)
        )
    
    if location:
        user_query = user_query.filter(
            Q(profession__location__icontains=location, profession__current=True, profession__is_deleted=False) 
            # Q(nextgendetails__location__icontains=location, nextgendetails__is_deleted=False) |
            # Q(maritaldetails__location__icontains=location)
        )
        
    if blood_group:
        # Convert blood group string to corresponding integer value
        blood_group_mapping = {
            'A+': 0, 'A-': 1, 'B+': 2, 'B-': 3,
            'AB+': 4, 'AB-': 5, 'O+': 6, 'O-': 7
        }
        blood_group_value = blood_group_mapping.get(blood_group.upper())
        
        if blood_group_value is not None:
            user_query = user_query.filter(
            Q(personaldetails__blood_group=blood_group_value) |
            Q(nextgendetails__blood_group=blood_group_value) |
            Q(maritaldetails__spouse_blood_group=blood_group_value)
            )

    if search_term:
        user_query = user_query.filter(
            Q(username__icontains   = search_term) |
            Q(email__icontains      = search_term) |
            Q(cadet_name__icontains = search_term) |
            Q(batch_number__icontains   = search_term) |
            Q(profile_status__icontains = search_term) |
            Q(fcc_details__cadet_name__icontains  = search_term) |
            Q(fcc_details__batch_number__icontains= search_term) |
            Q(fcc_details__cadet_number__icontains= search_term) |
            Q(fcc_details__house__icontains = search_term) |
            Q(fcc_details__from_year__icontains = search_term) |
            Q(fcc_details__to_year__icontains   = search_term) |
            Q(personaldetails__full_name__icontains = search_term) |
            Q(personaldetails__date_of_birth__icontains = search_term) |
            Q(personaldetails__cell__icontains  = search_term) |
            Q(personaldetails__whatsapp__icontains  = search_term) |
            Q(personaldetails__website__icontains   = search_term) |
            Q(personaldetails__social_media__icontains      = search_term) |
            Q(personaldetails__present_address__icontains   = search_term) |
            Q(personaldetails__permanent_address__icontains = search_term) |
            Q(education__college_name__icontains    = search_term) |
            Q(education__qualification__icontains   = search_term) |
            Q(education__subject__icontains         = search_term) |
            Q(education__passing_year__icontains    = search_term) |
            Q(profession__organization_name__icontains = search_term) |
            Q(profession__location__icontains = search_term) |
            Q(profession__profession_type__name__icontains = search_term) |
            Q(profession__profession_subtype__name__icontains = search_term) |
            Q(profession__custom_profession_type__icontains = search_term) |
            Q(profession__custom_profession_subtype__icontains = search_term) |
            Q(profession__department__icontains     = search_term) |
            Q(profession__designation__icontains    = search_term) |
            Q(profession__from_year__icontains      = search_term) |
            Q(profession__to_year__icontains        = search_term)
        ).distinct()
    
    # If user_list_type is 'filtered' and batch_number or house are provided, filter accordingly
    user_query = user_query.distinct()
    # Paginate the queryset
    paginator = Paginator(user_query, page_size)
    page = paginator.get_page(page_number)

    # Prepare data for each user
    user_data = []
    for user in page:
        user_info = {
            "user_pk"           : user.id,
            "email"             : user.email,
            "is_email_verified" : user.email_verified,
            "cadet_name"        : user.cadet_name,
            "batch_number"      : user.batch_number,
            "cadet_number"      : user.cadet_number,
            "profile_status"    : user.get_profile_status_display(),
            "lock_profile"      : "lock" if getattr(user, 'lock_profile', False) else "unlock",
            "fcc_details"       : [],
            "personal_details"  : [],
            "education"         : [],
            "profession"        : [],
            "images"            : [],
            "roles"             : []
        }

        # request_user_roles = UserRole.objects.filter(user=request.user).select_related('role')
        # request_user_role_names = [role.role.name.lower() for role in request_user_roles]

        # if 'representative' in request_user_role_names:
        #     # If the requesting user is a 'Batch Admin', only show roles for other 'Batch Admin' users
        #     roles = UserRole.objects.filter(user=user, role__name__iexact='Batch Admin').select_related('role')
            
        #     # Populate roles with role_id, role_name
        #     user_info["roles"] = [
        #         {
        #             "role_id": role.role.id,
        #             "role_name": role.role.name,
        #         }
        #         for role in roles
        #     ]
        # elif not any(role in request_user_role_names for role in ['admin', 'superadmin', 'superuser']):
        #     # If the requesting user does not have 'Master Admin', 'Super Admin', or 'Superuser' roles, return empty roles
        #     user_info["roles"] = []
        # else:
        #     # If the user has sufficient permissions, show all roles except 'Superuser' and 'Super Admin'
        #     roles = UserRole.objects.filter(user=user).select_related('role') \
        #         .exclude(role__name__iexact='Superuser') \
        #         .exclude(role__name__iexact='Super Admin')
            
        #     # Populate roles with role_id, role_name
        #     user_info["roles"] = [
        #         {
        #             "role_id": role.role.id,
        #             "role_name": role.role.name,
        #         }
        #         for role in roles
        #     ]


        request_user_roles = UserRole.objects.filter(user=request.user).select_related('role')
        request_user_role_names = [role.role.name.lower() for role in request_user_roles]


        if user.id == request.user.id:
    # If the current item in the list is the request user, show their own roles
            roles = UserRole.objects.filter(user=user).select_related('role')
            user_info["roles"] = [
                {
                    "role_id": role.role.id,
                    "role_name": role.role.name,
                }
                for role in roles
            ]
        elif 'super admin' in request_user_role_names:
            # Super Admin sees all except General User
            roles = UserRole.objects.filter(user=user).select_related('role') \
                .exclude(role__slug__iexact='general_user')
            user_info["roles"] = [
                {
                    "role_id": role.role.id,
                    "role_name": role.role.name,
                }
                for role in roles
            ]
        elif 'master admin' in request_user_role_names:
            # Master Admin sees only Batch Admin
            roles = UserRole.objects.filter(user=user).select_related('role') \
                .filter(role__name__iexact='Batch Admin') \
                .exclude(role__slug__iexact='super_admin')
            user_info["roles"] = [
                {
                    "role_id": role.role.id,
                    "role_name": role.role.name,
                }
                for role in roles
            ]
        else:
            # No access to roles
            user_info["roles"] = []

        # Get FCCDetails
        try:
            fcc = FCCDetails.objects.get(user=user)
            
            # Assuming fcc.house is the house name or a reference to FCCHouseNames
            house_name = fcc.house  # This is likely the house name, or a foreign key reference to FCCHouseNames
            if house_name:
                house_details = FCCHouseNames.objects.get(house_name=house_name)
                if not house_details:
                    return JsonResponse({
                        "status"        : "error",
                        "status_code"   : 404,
                        "message"       : "House details not found for user"
                    }, status=404)
                # Include both the house name and house color
                user_info["fcc_details"] = {
                    
                    "house"         : house_details.house_name,
                    "house_color"   : house_details.house_color,
                    "is_alive"      : fcc.is_alive,
                    
                }
        except FCCDetails.DoesNotExist:
            pass

        # Get PersonalDetails
        try:
            personal = PersonalDetails.objects.get(user=user)
            user_info["personal_details"] = {
                "cell"              : str(personal.cell),
                "whatsapp"          : str(personal.whatsapp),
                "website"           : personal.website,
                "social_media"      : personal.social_media,
                "permanent_address" : personal.permanent_address,
                "present_address"   : personal.present_address,
                "created_at"        : personal.created_at or "",
                "updated_at"        : personal.updated_at or "",
            }
        except PersonalDetails.DoesNotExist:
            
            user_info["personal_details"] = {
                "cell"              : "",
                "whatsapp"          : "",
                "website"           : "",
                "social_media"      : "",
                "permanent_address" : "",
                "created_at"        : "",
                "updated_at"        : "",
            }

        # Get Education
        education = Education.objects.filter(user=user , is_deleted=False)
        user_info["education"] = [
            {
                "college_name"  : edu.college_name,
                "qualification" : edu.qualification,
                "subject"       : edu.subject,
                "passing_year"  : edu.passing_year,
                "current"       : edu.current,
                "created_at"    : edu.created_at or "",
                "updated_at"    : edu.updated_at or "",
            }
            for edu in education
        ]

        # Get Profession
        profession = Profession.objects.filter(user=user , is_deleted=False)
        user_info["profession"] = [
            {
                "organization_name"  : prof.organization_name,
                "profession_type"    : prof.profession_type.name if prof.profession_type else "",
                "profession_subtype" : prof.profession_subtype.name if prof.profession_subtype else "",
                "department"        : prof.department,
                "designation"       : prof.designation, 
                "current"           : prof.current,
                "created_at"        : prof.created_at or "",
                "updated_at"        : prof.updated_at or "",
            }
            for prof in profession
        ]

        # Get Images
        # try:
        #     images = Images.objects.get(user=user)
        #     user_info["images"] = {
        #         "portrait_image": request.build_absolute_uri(images.portrait_image.url),
        #     }
        # except Images.DoesNotExist:
        #     pass
        
        # # Append user info to the list
        # user_data.append(user_info)
        
        try:
            images = Images.objects.get(user=user)
            portrait_image_url = (
                request.build_absolute_uri(images.portrait_image.url)
                if images.portrait_image and images.portrait_image.name
                else ""
            )
            user_info["images"] = {
                "portrait_image": portrait_image_url,
            }
        except Images.DoesNotExist:
            user_info["images"] = {
                "portrait_image": "",
            }
        
        # try:
        #     images = Images.objects.get(user=user)
        #     if images.portrait_image and images.portrait_image.name:
        #         try:
        #             # Attempt to access the file URL
        #             portrait_image_url = request.build_absolute_uri(images.portrait_image.url)
        #         except ValueError:
        #             # If the file is missing or invalid, fallback to an empty string
        #             portrait_image_url = ""
        #     else:
        #         portrait_image_url = ""
        #     user_info["images"] = {
        #         "portrait_image": portrait_image_url,
        #     }
        # except Images.DoesNotExist:
        #     user_info["images"] = {
        #         "portrait_image": "",
        #     }

        user_data.append(user_info)
    # Prepare pagination metadata
    return JsonResponse({
        "status"        : "success",
        "status_code"   : 200,
        "message"       : "User list retrieved successfully",
        "total_records" : paginator.count,
        "current_page"  : page.number,
        "total_pages"   : paginator.num_pages,
        "page_size"     : page_size,
        "data"          : user_data
    }, safe=False)

class BatchNumberListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        # Set up pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10  # Default page size is 10, can be overridden by the user

        # Get page size from request parameters (optional)
        page_size = request.query_params.get('page_size', 10)  # Default to 10 if not provided
        try:
            page_size = int(page_size)
        except ValueError:
            page_size = 10  # If not a valid number, default to 10
        
        paginator.page_size = page_size

        # Retrieve all unique batch numbers, sort them by batch_number
        batch_numbers = User.objects.filter(batch_number__isnull=False).values('batch_number').distinct().order_by('batch_number')
        
        # Get the paginated result
        result_page = paginator.paginate_queryset(batch_numbers, request)

        # Serialize the list of batch numbers
        serializer = BatchNumberSerializer(result_page, many=True)

        # Count the total number of unique batch numbers
        batch_count = batch_numbers.count()

        # Calculate the total number of pages
        total_pages = (batch_count // page_size) + (1 if batch_count % page_size > 0 else 0)

        # Prepare the response structure (removing count, next, and previous)
        response_data = {
            "status"        : "success",
            "statusCode"    : 200,
            "message"       : "Batch numbers retrieved successfully" if batch_count > 0 else "No batch numbers available",
            "page_size"     : page_size,
            "current_page"  : paginator.page.number,
            "total_pages"   : total_pages,
            "total_records" : batch_count,
            "data"          : serializer.data,
        }
        return Response(response_data, status=status.HTTP_200_OK)
    
class HouseListView(APIView):
    permission_classes = [IsAuthenticated]  # Ensure the user is authenticated
    
    def get(self, request, *args, **kwargs):
        # Retrieve all FCCDetails (house-related data), sorted by house name
        houses = FCCHouseNames.objects.all().order_by('house_name')
        
        # Serialize the list of houses
        serializer = HouseDetailsSerializer(houses, many=True)

        # Count the total number of houses
        house_count = houses.count()

        # Prepare the response structure
        response_data = {
            "status"        : "success",
            "statusCode"    : 200,
            "message"       : "Houses retrieved successfully" if house_count > 0 else "No houses available",
            "total_records" : house_count,
            "data"          : serializer.data,
        }

        return Response(response_data, status=status.HTTP_200_OK)

def get_filtered_user_roles(requesting_user, target_user):
    """
    Return a filtered list of roles for the target_user based on the requesting_user's permissions.
    If the requesting_user is the same as the target_user, return all roles of the target_user.
    """
    # If requesting user and target user are the same, return all roles for the target user
    if requesting_user == target_user:
        roles = UserRole.objects.filter(user=target_user).select_related('role')
        return [{"role_id": role.role.id, "role_name": role.role.name} for role in roles]

    request_user_roles = UserRole.objects.filter(user=requesting_user).select_related('role')
    request_user_role_names = [role.role.name.lower() for role in request_user_roles]

    # If requesting user has 'General User' role, return an empty list
    if 'general user' in request_user_role_names:
        return []

    # Get roles for target user
    roles = UserRole.objects.filter(user=target_user).select_related('role')

    # Apply filters based on requesting user's roles
    if 'super admin' in request_user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'general_user'])
    elif 'master admin' in request_user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin'])
    elif 'batch admin' in request_user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin', 'batch_admin'])
    elif 'general user' in request_user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin', 'batch_admin'])

    return [{"role_id": role.role.id, "role_name": role.role.name} for role in roles]

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_single_user_data(request):
    # Retrieve user_id from query parameters
    user_id = request.GET.get('user_id')
    
    # If user_id is not provided, use the authenticated user
    if not user_id:
        user = request.user
    else:
        try:
            user = User.objects.exclude(is_superuser=True).get(id=user_id)
        except User.DoesNotExist:
            return Response({
                'status'        : 'error',
                'message'       : 'User not found',
                'status_code'   : 404
            }, status=404)

    # Initialize dictionaries for optional data
    personal_details_data   = {}
    education_data          = []
    profession_data         = []
    images_data             = {}
    
    try:
        personal_details = PersonalDetails.objects.get(user=user)
        personal_details_data = {
            "full_name"         : personal_details.full_name or "",
            "whatsapp"          : str(personal_details.whatsapp) if personal_details.whatsapp else "",
            "cell"              : str(personal_details.cell) if personal_details.cell else "",
            "website"           : personal_details.website or "",
            "social_media"      : personal_details.social_media or "",
            "present_address"   : personal_details.present_address or "",
            "facebook"          : personal_details.facebook or "",
            "linkedin"          : personal_details.linkedin or "",
            "twitter"           : personal_details.twitter or "",
            "instagram"         : personal_details.instagram or "",
            "telegram"          : personal_details.telegram or "",
            "date_of_birth"     : personal_details.date_of_birth or "",
        }
    except PersonalDetails.DoesNotExist:
        pass

    try:
        education = Education.objects.filter(user=user, is_deleted=False)
        education_data = [
            {
                "grade"         : edu.grade or "",
                "college_name"  : edu.college_name or "",
                "qualification" : edu.qualification or "",
                "subject"       : edu.subject or "",
                "passing_year"  : edu.passing_year or "",
                "current"       : edu.current   if edu.current else False,
                "description"   : edu.description or "",

            } for edu in education
        ]
    except Education.DoesNotExist:
        pass

    try:
        profession = Profession.objects.filter(user=user , is_deleted=False)
        profession_data = [
            {
                "organization_name"  : prof.organization_name or "",
                "profession_type"    : prof.profession_type.name if prof.profession_type else "",
                "profession_subtype" : prof.profession_subtype.name if prof.profession_subtype else "",
                "department"        : prof.department or "",
                "designation"       : prof.designation or "",
                "current"           : prof.current if prof.current else False,
            } for prof in profession
        ]
    except Profession.DoesNotExist:
        pass

    try:
        images = Images.objects.get(user=user)
        if images and images.portrait_image and images.portrait_image.name:  # Check if file exists
            images_data = {
                "portrait_image": request.build_absolute_uri(images.portrait_image.url),
            }
        else:
            images_data = {
                "portrait_image": "",
            }
    except Images.DoesNotExist:
        images_data = {
            "portrait_image": "",
        }

    try:
        fcc = FCCDetails.objects.get(user=user)
        house_name = fcc.house if fcc else None
        house_details = None  # Initialize house_details with a default value

        if house_name:
            house_details = FCCHouseNames.objects.filter(house_name=house_name).first()
    except FCCDetails.DoesNotExist:
        fcc = None  # Ensure fcc is set to None if FCCDetails does not exist
        house_details = None
    
    # Construct user info
    user_info = {
        "user_pk"           : user.id,
        "email"             : user.email,
        "is_email_verified" : user.email_verified,
        "cadet_number"      : user.cadet_number or "",
        "cadet_name"        : getattr(user, 'cadet_name', ''),
        "batch_number"      : getattr(user, 'batch_number', ''),
        "lock_profile_status": "lock" if getattr(user, 'lock_profile', False) else "unlock",
        "phone_number"      : getattr(personal_details_data, 'cell', ''),
        "house_name"        : house_details.house_name if house_details else "",
        "house_color"       : house_details.house_color if house_details else "",
        "is_alive"          : fcc.is_alive if fcc else False,
        "roles"             : [],
        "profile_status"    : user.get_profile_status_display(),
        "personal_details"  : personal_details_data or {},
        "education"         : education_data or [],
        "work"              : profession_data or [],
        "images"            : images_data or {},
    }

    # Populate roles
    roles = UserRole.objects.filter(user=user).select_related('role')
    print("Roles for user:", roles)
    user_info["roles"] = get_filtered_user_roles(request.user, user)

    return JsonResponse({
        "status"        : "success",
        "status_code"   : 200,
        "message"       : "User data retrieved successfully",
        "data"          : user_info
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_roles(request):
    user_id = request.data.get('user_id')

    if not user_id:
        return Response({
            'status'    : 'error',
            'message'   : 'User ID is required',
            'status_code': 400
        }, status=400)

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({
            'status'        : 'error',
            'message'       : 'User not found',
            'status_code'   : 404
        }, status=404)

    # Check the role of the requesting user
    request_user_roles = UserRole.objects.filter(user=request.user).select_related('role')
    request_user_role_names = [role.role.name.lower() for role in request_user_roles]

    # If the requesting user has the role 'General User', return empty roles
    if 'general user' in request_user_role_names:
        return JsonResponse({
            "status"        : "success",
            "status_code"   : 200,
            "message"       : "User roles retrieved successfully",
            "data"          : []
        })

    # Fetch roles for the requested user
    roles = UserRole.objects.filter(user=user).select_related('role')
    
    # Prepare role names for comparison (case-insensitive)
    user_role_names = [role.role.name for role in request_user_roles]

    # Case 1: If the user is 'Super Admin', exclude 'Super Admin' and 'General User'
    if 'Super Admin' in user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin'])

    # Case 2: If the user is 'Master Admin', exclude 'Super Admin' and 'Master Admin'
    elif 'Master Admin' in user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin'])

    # Case 3: If the user has 'Batch Admin' role, exclude 'Super Admin', 'Master Admin', and 'Batch Admin'
    elif 'Batch Admin' in user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin', 'batch_admin'])

    # Case 4: If the user has 'General User' role, exclude all admin roles and 'General User'
    elif 'General User' in user_role_names:
        roles = roles.exclude(role__slug__in=['super_admin', 'master_admin', 'batch_admin', 'general_user'])
    # Exclude 'superadmin' and 'superuser' roles if the requesting user is not a 'superadmin'
    # if 'superadmin' not in request_user_role_names:
    #     roles = roles.exclude(role__name__iexact='Super Admin').exclude(role__name__iexact='Superuser')
    # elif 'superadmin' in request_user_role_names:
    #     roles = roles.exclude(role__name__iexact='Superuser').exclude(role__name__iexact='Super Admin')
    
    # Prepare role data
    roles_data = [{"role_id": role.role.id, "role_name": role.role.name} for role in roles]

    return JsonResponse({
        "status"        : "success",
        "status_code"   : 200,
        "message"       : "User roles retrieved successfully",
        "data"          : roles_data
    })

class AwaitingOnboardingUserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            users = User.objects.filter(is_password_set=False).exclude(is_superuser=True).order_by('-created_at')
            batch_number = request.GET.get('batch_number')
            if batch_number:
                if not batch_number.isdigit():
                    return Response({
                        "status": "error",
                        "status_code": 400,
                        "message": "Invalid batch_number. It should be an integer.",
                        "data": []
                    }, status=status.HTTP_400_BAD_REQUEST)
                users = users.filter(batch_number=int(batch_number))

            # seven_days_ago = timezone.now() - timedelta(days=7)
            seven_days_ago = timezone.now() - timedelta(minutes=5)
            # print(f"Seven days ago: {seven_days_ago}")
            filtered_users = []
            for user in users:
                last_invite = InviteLog.objects.filter(to_email=user.email).order_by('-created_at').first()
                if not last_invite or last_invite.created_at <= seven_days_ago:
                    filtered_users.append(user)

            # Manual Pagination 
            total_records = len(filtered_users)
            page_size = request.GET.get('page_size')
            page = request.GET.get('page')
            try:
                page_size = int(page_size) if page_size else 10
                page = int(page) if page else 1
                if page_size <= 0: page_size = 10
                if page <= 0: page = 1
            except ValueError:
                page_size = 10
                page = 1

            total_page = math.ceil(total_records / page_size) if page_size else 1

            start = (page - 1) * page_size
            end = start + page_size
            users_page = filtered_users[start:end]

            # Error response if page is out of range
            if page > total_page and total_records > 0:
                return Response({
                    "status": "error",
                    "status_code": 400,
                    "message": "Invalid page. No data found.",
                    "data": []
                }, status=status.HTTP_400_BAD_REQUEST)

            serializer = AwaitingOnboardingUserSerializer(users_page, many=True)
            return Response({
                "status": "success",
                "status_code": 200,
                "message": "Data fetched successfully",
                "total_records": total_records,
                "total_page": total_page,
                "page_size": page_size,
                "current_page": page,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "status": "error",
                "status_code": 500,
                "message": f"An unexpected error occurred: {str(e)}",
                "data": []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
