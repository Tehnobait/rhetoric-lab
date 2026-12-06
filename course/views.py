from django.shortcuts import render


# Временная страница списка тем курса до шага 3
def topic_list(request):
    return render(request, "course/topic_list.html")


# Временная страница выбранной темы до шага 3
def topic_detail(request, pk):
    return render(request, "course/topic_detail.html", {"pk": pk})
