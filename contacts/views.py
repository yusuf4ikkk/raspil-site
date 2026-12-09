from django.shortcuts import render

from orders.views import order_form_context


def contacts_page(request):
    return render(request, "contacts/contacts.html", order_form_context())
