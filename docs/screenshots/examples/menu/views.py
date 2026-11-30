from django.shortcuts import render


def dynamic(request):
    """Show default dynamic page"""

    dynamic_content = [
        {
            "text": "Dynamic Stuff",
            "nodes": [
                {
                    "route": "dynamic",
                    "text": "Dynamic",
                    "icon": "fa fa-circle",
                },
            ],
        },
    ]

    return render(request, "dynamic.html", {"ADMINLTE2_MENU_FIRST": dynamic_content})
