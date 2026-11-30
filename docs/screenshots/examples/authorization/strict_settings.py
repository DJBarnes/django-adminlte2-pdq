# Sidebar menu definition.
ADMINLTE2_MENU = [
    {
        "text": "Home",
        "nodes": [
            {
                "route": "home",
                "text": "Home",
                "icon": "fa fa-dashboard",
            },
            {
                "route": "sample_form",
                "text": "Sample Form",
                "icon": "fa fa-list-alt",
            },
            {
                "route": "sample1",
                "text": "Sample1",
                "icon": "fa fa-bank",
            },
            {
                "route": "sample2",
                "text": "Sample2",
                "icon": "fa fa-building",
            },
            {
                "route": "demo-css",
                "text": "Demo CSS",
                "icon": "fa fa-file",
            },
        ],
    },
]
# Ensures that we are using the Strict Policy.
ADMINLTE2_USE_STRICT_POLICY = True
# The home route, which the permission whitelist includes by default.
ADMINLTE2_HOME_ROUTE = "home"
