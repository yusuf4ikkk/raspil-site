from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from services.models import Service


class StaticSitemap(Sitemap):
    protocol = "https"
    i18n = True
    alternates = True
    x_default = True

    def items(self):
        return [
            ("main:index", 1.0, "weekly"),
            ("services:list", 0.8, "monthly"),
            ("main:prices", 0.8, "monthly"),
            ("assistant:page", 0.8, "monthly"),
            ("main:equipment", 0.6, "monthly"),
            ("main:process", 0.6, "monthly"),
            ("main:faq", 0.5, "monthly"),
            ("portfolio:gallery", 0.6, "weekly"),
            ("contacts:page", 0.7, "monthly"),
            ("main:privacy", 0.1, "yearly"),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]


class ServiceSitemap(Sitemap):
    protocol = "https"
    i18n = True
    alternates = True
    x_default = True
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Service.objects.filter(is_active=True)


sitemaps = {"static": StaticSitemap, "services": ServiceSitemap}
