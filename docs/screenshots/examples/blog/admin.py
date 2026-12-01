from django.contrib import admin

from adminlte2_pdq.admin_menu import AdminMenu

from .models import Comment, Post


# Register Post model with admin.
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    """The blog's posts, newest first."""

    list_display = ("title", "author", "published", "is_draft")
    list_filter = ("is_draft", "published")
    search_fields = ("title",)


# Update icon for Post model in admin menu.
AdminMenu.set_model_icon("Post", "fa fa-pencil-square-o")

# Register Comment model with admin.
admin.site.register(Comment)
# Update icon for Comment model in admin menu.
AdminMenu.set_model_icon("Comment", "fa fa-comment")

# Update icon for Blog app in admin menu.
AdminMenu.set_app_icon("Blog", "fa fa-newspaper-o")

# Icons for apps this project doesn't own, such as Django's own auth app.
# Update icon for User model in admin menu.
AdminMenu.set_model_icon("User", "fa fa-user")
# Update icon for Group model in admin menu.
AdminMenu.set_model_icon("Group", "fa fa-group")
# Update icon for Authentication and Authorization app in admin menu.
AdminMenu.set_app_icon("Authentication and Authorization", "fa fa-user")
