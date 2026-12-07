"""drover URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/2.2/topics/http/urls/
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
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from drover.views import prose_attachment_disabled

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "prose/attachment/",
        prose_attachment_disabled,
        name="prose_upload_attachment",
    ),
    path("groups/", include("groups.urls")),
    path("users/", include("users.urls")),
    path("s/", include("shortener.urls")),
    path("favicon.ico", RedirectView.as_view(url=settings.STATIC_URL + "img/drover_o.svg")),
    path("", include("public.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT)
