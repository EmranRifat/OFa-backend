"""
URL configuration for ofa project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("maintenance/", admin.site.urls),
    path("api/users/", include("users.urls")),
    path("api/fcc/", include("fcc_app.urls")),
    path("api/logs/", include("api_logs.urls")),
    # path("audit_log/", include("audit_log.urls")),
    
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
admin.site.site_header = "Old Faujdarhat Association Master Admin"

admin.site.site_title = "OFA Master Admin"

admin.site.index_title = "Welcome to OFA Master Admin Page"