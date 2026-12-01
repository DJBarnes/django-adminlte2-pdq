from django.apps import AppConfig


class BlogConfig(AppConfig):
    """The Blog app from the admin docs' examples."""

    name = "docs.screenshots.examples.blog"
    label = "blog"
    verbose_name = "Blog"
    default_auto_field = "django.db.models.BigAutoField"
