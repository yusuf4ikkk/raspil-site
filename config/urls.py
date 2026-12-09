from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve

from main.sitemaps import sitemaps
from main.views import robots_txt

admin.site.site_header = "Управление сайтом мастерской"
admin.site.site_title = "Админка мастерской"
admin.site.index_title = "Содержимое сайта и заявки"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("robots.txt", robots_txt, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("api/assistant/", include("assistant.api_urls")),
]

# Страницы сайта на трёх языках: русский — без префикса (/uslugi/),
# кыргызский и английский — с префиксом (/ky/uslugi/, /en/uslugi/).
urlpatterns += i18n_patterns(
    path("uslugi/", include("services.urls")),
    path("galereya/", include("portfolio.urls")),
    path("kontakty/", include("contacts.urls")),
    path("zayavka/", include("orders.urls")),
    path("kalkulyator/", include("assistant.urls")),
    path("", include("main.urls")),
    prefix_default_language=False,
)

handler404 = "main.views.error_404"

# Загруженные через админку фотографии. На сервере лучше раздавать их через nginx,
# но для небольшого сайта можно включить SERVE_MEDIA=True в .env.
if settings.DEBUG or settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
