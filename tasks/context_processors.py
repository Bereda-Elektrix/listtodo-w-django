from django.urls import reverse
from django.utils.http import urlencode

def calendar_nav(request):
    status = request.GET.get("status") or "all"
    def link(days):
        query = {"status": status, "days": str(days)}
        return f"{reverse('tasks:list')}?{urlencode(query)}"
    return {"calendar_nav": {"d7": link(7), "d14": link(14), "all": link("all")}}
