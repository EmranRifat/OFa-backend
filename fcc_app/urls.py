from django.urls    import path
from .views.user_list import get_all_users , BatchNumberListView , HouseListView , get_single_user_data , get_user_roles , AwaitingOnboardingUserListView
from .views.fd      import create_or_update_fcc_details , get_self_fcc_details
from .views.pd      import create_or_update_personal_details , get_self_personal_details , delete_social_media_entry
from .views.ed      import create_or_update_educations , get_self_educations , delete_education
from .views.pfd     import create_or_update_professions , get_self_professions , delete_profession
from .views.md      import create_or_update_marital_details ,marital_choices , get_marital_details
from .views.nzd     import create_or_update_nextgen_details , get_self_nextgen_details , delete_next_gen
from .views.ui      import upload_images , get_uploaded_images , delete_images
from .views.batch_management import get_all_batch , get_batch_years
from .views.role_manage import promote_demote_user
from .views.professions import profession_type_list , profession_sub_type_list
from fcc_app.views.field_config import get_field_configuration, get_all_model_configurations

urlpatterns = [
    path('v1/create-or-update-fcc-details/'        , create_or_update_fcc_details,         name='create-or-update-fcc-details'),
    path('v1/create-or-update-pd-details/'         , create_or_update_personal_details ,   name='create-or-update-pd-details'),
    path('v1/create-or-update-educations/'         , create_or_update_educations ,         name='create-or-update-educations'),
    path('v1/create-or-update-professions/'        , create_or_update_professions ,        name='create-or-update-professions'),
    # Marital Details
    path('v1/get-marital-choices/'                 , marital_choices ,                  name='marital_choices'),
    path('v1/create-or-update-marital-details/'    , create_or_update_marital_details ,    name='create-or-update-marital-details'),
    # NextGen Details
    path('v1/create-or-update-nextgen-details/'    , create_or_update_nextgen_details ,    name='create-or-update-nextgen-details'),
    path('v1/upload-images/'                       , upload_images ,                       name='upload-images'),
    # User Lists and Details
    path('v1/user-lists/'                           , get_all_users ,                           name='user-list'),
    path('v1/batch-numbers/', BatchNumberListView.as_view(), name='batch-number-list'),
    path('v1/house-details/', HouseListView.as_view(), name='house-list'),
    
    path('v1/user-data/' , get_single_user_data , name='user-data-get'),
    path('v1/awaiting-onboarding-users/' , AwaitingOnboardingUserListView.as_view() , name='awaiting-onboarding-users'),
    
    path('v1/get-all-batch/' , get_all_batch , name='get-all-batch'),
    path('v1/get-batch-years/' , get_batch_years , name='get-batch-years'),
    
    path('v1/promote-demote-user/' , promote_demote_user , name='promote-demote-user'),
    
    path('v1/get-self-fcc-details/' , get_self_fcc_details , name='get-self-fcc-details'),
    path('v1/get-self-personal-details/' , get_self_personal_details , name='get-self-personal-details'),
    path('v1/get-self-educations/' , get_self_educations , name='get-self-educations'),
    path('v1/get-self-nextgen-details/' , get_self_nextgen_details , name='get-self-nextgen-details'),
    path('v1/get-self-professions/' , get_self_professions , name='get-self-professions'),
    path('v1/get-uploaded-images/' , get_uploaded_images , name='get-uploaded-images'),
    path('v1/get-marital-details/' , get_marital_details , name='get-marital-details'),
    
    path('v1/delete-education/' , delete_education , name='delete-education'),
    path('v1/delete-next-gen/' , delete_next_gen , name='delete-next-gen'),
    path('v1/delete-profession/' , delete_profession , name='delete-profession'),
    path('v1/delete-images/' , delete_images , name='delete-images'),
    path('v1/delete-social-media/' , delete_social_media_entry , name='delete-social-media'),
    
    path('v1/get-user-roles/' , get_user_roles , name='get-user-roles'),
    
    path('v1/get-profession-types/' , profession_type_list , name='get-profession-types'),
    path('v1/get-profession-sub-types/' , profession_sub_type_list , name='get-profession-sub-types'),
    
    # Field Configuration APIs
    path('v1/field-config/', get_field_configuration, name='get-field-configuration'),
    path('v1/field-config-models/', get_all_model_configurations, name='get-all-model-configurations'),
]