from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Traiteur Géraldine · configuration"
admin.site.site_title = "Configuration du portail"
admin.site.index_title = "Réservé à l'administrateur"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("portail.urls")),
]
