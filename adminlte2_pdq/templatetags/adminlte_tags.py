"""
Django AdminLTE2 Template Tags

Collection of template tags to make rendering things easier.
"""

from collections.abc import Iterable
from hashlib import md5
import logging
import re
from typing import Any

from django import template
from django.contrib.auth.views import redirect_to_login
from django.contrib.messages.storage.base import Message
from django.forms import BaseForm, BaseFormSet, BoundField, Media
from django.template import Context
from django.shortcuts import resolve_url
from django.urls import NoReverseMatch, Resolver404, resolve, reverse
from adminlte2_pdq.app_settings import app_settings


# Logging Initialization.
logger = logging.getLogger(__name__)


# Template tag registration.
register = template.Library()


# |-----------------------------------------------------------------------------
# | Helper methods for the template tags below
# |-----------------------------------------------------------------------------


def _update_errors_with_formset_data(errors: dict[str, Any], formset: Any) -> dict[str, Any]:
    """
    Inspect a formset, determine what types of errors it has, and then return a
    dictionary with the formsets that contain errors and what types of errors.

    The formset can be any object with a formset's error methods. Others raise an AttributeError that says so.

    :param errors: List of errors.
    :param formset: formset that may have errors.
    :return: errors.
    """
    try:
        # Determine error options.
        use_error_summary = getattr(formset, "adminlte2_use_error_summary", True)

        # If the formset has opted in for using the error summary
        if use_error_summary:
            total_error_count = formset.total_error_count()
            if total_error_count > 0:
                non_form_error_count = len(formset.non_form_errors())
                if non_form_error_count > 0:
                    errors["has_non_form_errors"] = True

                form_error_count = total_error_count - non_form_error_count
                # If the formset has any errors at all
                if form_error_count > 0:
                    # Go through each form and collect the errors
                    for form in formset.forms:
                        _update_errors_with_form_data(errors, form)
        return errors
    # Trying to access a property that does not exist. Give some helpful text in error.
    except AttributeError as attribute_error:
        error_message = (
            f"The object that you are trying to use for rendering out the formset"
            f" and it's subsequent formset errors does not contain required attributes."
            f" Original Error: {attribute_error}"
        )
        raise AttributeError(error_message) from attribute_error


def _update_errors_with_form_data(errors: dict[str, Any], form: Any) -> dict[str, Any]:
    """
    Inspect a form, determine what types of errors it has, and then return a
    dictionary with the forms that contain errors and what types of errors.

    The form can be any object with a form's error methods. Others raise an AttributeError that says so.

    :param errors: List of errors.
    :param form: form that may have errors.
    :return: errors.
    """
    try:
        # Determine error options.
        use_error_summary = getattr(form, "adminlte2_use_error_summary", True)
        show_field_errors_in_summary = getattr(form, "adminlte2_show_field_errors_in_summary", False)

        # If the form has not disabled using the error summary
        if use_error_summary:
            # If the form has errors
            if form.errors:
                # If there are more field errors than non field errors, which will
                # always be true unless the only errors are non field errors.
                if len(form.errors) > len(form.non_field_errors()):
                    errors["has_field_errors"] = True
                    # The form could have field and non_field errors. Flip the non_field bool
                    if form.non_field_errors():
                        errors["has_non_field_errors"] = True

                    if show_field_errors_in_summary:
                        errors["forms"].append(form)
                else:
                    # The only errors are non_field_errors, so flip the bool
                    errors["has_non_field_errors"] = True

        return errors
    # Trying to access property that does not exist. Give some helpful text in error.
    except AttributeError as attribute_error:
        error_message = (
            f"The object that you are trying to use for rendering out the forms"
            f" and it's subsequent form errors does not contain required attributes."
            f" Original Error: {attribute_error}"
        )
        raise AttributeError(error_message) from attribute_error


# |-----------------------------------------------------------------------------
# | Render Inclusion Template Tags
# |-----------------------------------------------------------------------------


@register.inclusion_tag("adminlte2/partials/_form_error_summary.html", takes_context=True)
def render_form_error_summary(context: Context) -> dict[str, Any]:
    """
    Determine if the context contains forms or formsets that should be
    checked for errors, and then add any found errors to the context so they
    can be rendered out at the top of the page.

    :param context: Context for the template.
    :return: Context for the template.
    """

    # Initialize the errors dictionary
    errors: dict[str, Any] = {
        "forms": [],
        "has_non_form_errors": False,
        "has_non_field_errors": False,
        "has_field_errors": False,
    }

    if "adminlte2_formset_list" in context:
        for formset in context["adminlte2_formset_list"]:
            _update_errors_with_formset_data(errors, formset)
    elif "formset" in context:
        _update_errors_with_formset_data(errors, context["formset"])
        context["adminlte2_formset_list"] = [context["formset"]]
    else:
        context["adminlte2_formset_list"] = []

    if "adminlte2_form_list" in context:
        for form in context["adminlte2_form_list"]:
            _update_errors_with_form_data(errors, form)
    elif "form" in context:
        _update_errors_with_form_data(errors, context["form"])
        context["adminlte2_form_list"] = [context["form"]]
    else:
        context["adminlte2_form_list"] = []

    return {
        "error_list": errors,
        "adminlte2_formset_list": context["adminlte2_formset_list"],
        "adminlte2_form_list": context["adminlte2_form_list"],
    }


@register.inclusion_tag("adminlte2/partials/_form.html")
def render_fields(
    *fields_to_render: BoundField, labels: bool = True, media: Media | None = None, **kwargs: Any
) -> dict[str, Any]:
    """
    Render given fields with optional labels.

    :param fields_to_render: List or tuple of fields to render out.
    :param labels: Whether to use labels for fields. Defaults to True.
    :param media: Media that needs to be used in the form. Defaults to None.
    :return: Context to use with template.
    """
    hidden_fields = []
    visible_fields = []
    for bound_field in fields_to_render:
        if bound_field.field.widget.is_hidden:
            hidden_fields.append(bound_field)
        else:
            visible_fields.append(bound_field)
    return {
        "fields_to_render": fields_to_render,
        "bold_required": app_settings.BOLD_REQUIRED_FIELDS,
        "asterisk_required": app_settings.ASTERISK_REQUIRED_FIELDS,
        "hidden_fields": hidden_fields,
        "visible_fields": visible_fields,
        "labels": labels,
        "media": media,
    }


@register.inclusion_tag("adminlte2/partials/_form.html")
def render_form(
    form: BaseForm | None, labels: bool = True, media: Media | None = None, **kwargs: Any
) -> dict[str, Any]:
    """
    Render a vertical form where fields are always below the label.

    :param form: Form to render.
    :param labels: Whether to use labels for fields. Defaults to True.
    :param media: Media that needs to be used in the form. Defaults to None.
    :return: Fields to render.
    """
    if form:
        media = form.media
    fields_to_render = list(form) if form else []
    return render_fields(*fields_to_render, labels=labels, media=media, **kwargs)


@register.inclusion_tag("adminlte2/partials/_horizontal_form.html")
def render_horizontal_fields(
    *fields_to_render: BoundField, labels: bool = True, media: Media | None = None, **kwargs: Any
) -> dict[str, Any]:
    """
    Render given fields with optional labels horizontally.

    :param fields_to_render: List or tuple of fields to render.
    :param labels: Whether to use labels for fields. Defaults to True.
    :param media: Media that needs to be used in the form. Defaults to None.
    :return: Context to use with template.
    """
    hidden_fields = []
    visible_fields = []
    for bound_field in fields_to_render:
        if bound_field.field.widget.is_hidden:
            hidden_fields.append(bound_field)
        else:
            visible_fields.append(bound_field)
    return {
        "fields_to_render": fields_to_render,
        "bold_required": app_settings.BOLD_REQUIRED_FIELDS,
        "asterisk_required": app_settings.ASTERISK_REQUIRED_FIELDS,
        "hidden_fields": hidden_fields,
        "visible_fields": visible_fields,
        "labels": labels,
        "media": media,
    }


@register.inclusion_tag("adminlte2/partials/_horizontal_form.html")
def render_horizontal_form(
    form: BaseForm | None, labels: bool = True, media: Media | None = None, **kwargs: Any
) -> dict[str, Any]:
    """
    Render a horizontal form.

    :param form: The form to render.
    :param labels: Whether to use labels for fields. Defaults to True.
    :param media: Media that needs to be used in the form. Defaults to None.
    :return: Context for the template.
    """
    if form:
        media = form.media
    fields_to_render = list(form) if form else []
    return render_horizontal_fields(*fields_to_render, labels=labels, media=media, **kwargs)


@register.inclusion_tag("adminlte2/partials/_horizontal_formset.html")
def render_horizontal_formset(formset: BaseFormSet, section_heading: str) -> dict[str, Any]:
    """
    Render a horizontal formset.

    :param formset: The formset to render.
    :param section_heading: The section header to render.
    :return: Context for the template.
    """
    return {
        "formset": formset,
        "section_heading": section_heading,
    }


# |-----------------------------------------------------------------------------
# | Value Simple Template Tags
# |-----------------------------------------------------------------------------


@register.simple_tag()
def get_login_url() -> str:
    """Get the log in URL from Django's LOGIN_URL setting."""
    return app_settings.login_url


@register.simple_tag(takes_context=True)
def get_sign_in_url(context: Context) -> str:
    """Get the URL of the sign in links that logged-out users see: Django's LOGIN_URL, with the current page as next
    when ADMINLTE2_USE_LOGIN_NEXT is True, so signing in comes back to it.

    Empty when LOGIN_URL is a route name or path that the project's URLs don't have, so no link goes to a missing
    page.
    """
    try:
        login_url = resolve_url(app_settings.login_url)
        if login_url.startswith("/"):
            resolve(login_url.split("?")[0])
    except (NoReverseMatch, Resolver404):
        return ""
    request = context.get("request")
    if not app_settings.USE_LOGIN_NEXT or request is None:
        return login_url
    return redirect_to_login(request.get_full_path(), login_url).url


@register.simple_tag()
def get_logout_url() -> str:
    """Get the log out URL from the ADMINLTE2_LOGOUT_URL setting."""
    return app_settings.LOGOUT_URL


@register.simple_tag()
def get_home_url() -> str:
    """Get the home URL from the settings and default to the adminlte2_pdq home."""
    return reverse(app_settings.HOME_ROUTE)


@register.simple_tag()
def get_logo_text() -> str:
    """Get the logo text from the settings and default to AdminLTE"""
    return app_settings.LOGO_TEXT


@register.simple_tag()
def get_logo_text_small() -> str:
    """Get the logo text small from the settings and default to ALTE"""
    return app_settings.LOGO_TEXT_SMALL


@register.simple_tag()
def get_version() -> str:
    """Get the version shown in the footer from the settings. Empty when it isn't set, and the footer shows none."""
    return app_settings.VERSION


@register.simple_tag()
def get_skin_class() -> str:
    """Get the skin class to use from the settings and default to skin-blue"""
    return app_settings.SKIN_CLASS


def _skin_color(skin_class: str) -> str:
    """Return the color of a skin class: "blue" for skin-blue, skin-blue-light, and skin-blue-dark."""
    match = re.fullmatch(r"skin-(.+?)(?:-light|-dark)?", skin_class)
    return match.group(1) if match else "blue"


@register.simple_tag()
def get_skin_class_light() -> str:
    """Get the skin class to use when following the browser and the browser is in light mode.

    Defaults to ADMINLTE2_SKIN_CLASS, or its -light version when that is a dark skin.
    """
    if app_settings.SKIN_CLASS_LIGHT is not None:
        return app_settings.SKIN_CLASS_LIGHT
    default = get_skin_class()
    if default.endswith("-dark"):
        default = f"skin-{_skin_color(default)}-light"
    return default


@register.simple_tag()
def get_skin_class_dark() -> str:
    """Get the skin class to use when following the browser and the browser is in dark mode.

    Defaults to the -dark version of ADMINLTE2_SKIN_CLASS.
    """
    if app_settings.SKIN_CLASS_DARK is not None:
        return app_settings.SKIN_CLASS_DARK
    return f"skin-{_skin_color(get_skin_class())}-dark"


@register.simple_tag()
def get_consistent_colors() -> tuple[str, ...]:
    """Get the parts of ADMINLTE2_CONSISTENT_COLORS to load, in load order, such as ("tables", "buttons").

    Empty, so false in a template, when the setting is False, its default.
    """
    return app_settings.CONSISTENT_COLORS


@register.simple_tag()
def get_message_items(messages: Iterable[Message] | None) -> list[dict[str, Any]]:
    """The messages to show, each as a dict with the message, and with the messages its alert shows.

    With ADMINLTE2_GROUP_MESSAGES off, each message is its own item, in the order the messages were added. With it
    on, the messages of each level are one item, most severe level first, and "message" is the level's first message.
    "message_list" holds the level's messages when there are two or more, and is None for a single message, so a
    single message looks the same either way.
    """
    message_list = list(messages or [])
    if not app_settings.GROUP_MESSAGES:
        return [{"message": message, "message_list": None} for message in message_list]
    by_level: dict[int, list[Message]] = {}
    for message in message_list:
        by_level.setdefault(message.level, []).append(message)
    return [
        {"message": level_messages[0], "message_list": level_messages if len(level_messages) > 1 else None}
        for _level, level_messages in sorted(by_level.items(), key=lambda item: item[0], reverse=True)
    ]


@register.simple_tag()
def get_skin_follow_browser() -> bool:
    """Get whether the skin follows the browser's light or dark mode. Defaults to True."""
    return app_settings.SKIN_FOLLOW_BROWSER


@register.simple_tag()
def get_datetime_widget() -> str:
    """Get a generic setting from the settings file"""
    return app_settings.DATETIME_WIDGET


@register.simple_tag()
def get_date_widget() -> str:
    """Get a generic setting from the settings file"""
    return app_settings.DATE_WIDGET


@register.simple_tag()
def get_time_widget() -> str:
    """Get a generic setting from the settings file"""
    return app_settings.TIME_WIDGET


@register.simple_tag(takes_context=True)
def get_avatar_url(
    context: Context,  # noqa: ARG001
    user: Any = None,
    email: str | None = None,
    size: int | str | None = None,
    default: str = "mp",
) -> str:
    """
    Get a gravatar image url.
    If no image is found, gravatar will return an image based on the 'default'
    keyword. See http://en.gravatar.com/site/implement/images/ for more info.

    This function will get the profile email in this order:
        The 'email' argument,
        The 'user' argument if it has an 'email' attribute.

    NOTE: Method does not work if context is not taken in despite it not using it.

    :param context: Context that is not used.
    :param user: User that may have an email that can be used for gravatar.
    :param email: Email that can be used for gravatar.
    :param size: Size if it needs to be overridden.
    :param default: The default gravatar that will be used if no email.
    """
    if not size:
        size = 25

    email = email or ""

    if not email and user and hasattr(user, "email"):
        email = user.email or ""

    hashcode = md5(email.encode("utf-8")).hexdigest()
    size = size or ""

    return f"https://www.gravatar.com/avatar/{hashcode}?s={size}&d={default}"


@register.inclusion_tag("adminlte2/partials/_user_image_initials.html", takes_context=True)
def user_image_initials(
    context: Context,
    user: Any = None,
    email: str | None = None,
    initials: str | None = None,
    first_name: str = "",
    last_name: str = "",
    size: int | str | None = None,
    class_name: str = "",
) -> dict[str, Any]:
    """
    Show user gravatar, initials, or gravatar default mystery person as image

    Attempt to use/create initials of the user in the style of a profile picture.
    Overlay with the user's gravatar image or a blank one if the user does not
    exist. If initials can not be created, change the gravatar default from blank
    to the standard mystery person.

    If the user is passed in, the user will be used for the base information.
    Information can be overridden by other key word arguments.
    If the user is NOT passed in, key word arguments for each piece of information
    should be used.

    :param context: Context for the template.
    :param user: The user to use for information.
    :param email: The email to use for information.
    :param initials: The initials to use in place of generated ones.
    :param first_name: The first name to use in place of the users.
    :param last_name: The last name to use in place of the users.
    :param size: Width and height of the image in pixels. Default is 25.
    :param class_name: CSS classes to add to the image, such as img-circle or user-image.
    :return: Context for template.
    """

    gravatar_default = "blank"

    # If there is a user, and first and last name are not provided, get the
    # first and last name from the passed in user.
    if user:
        if not first_name and hasattr(user, "first_name"):
            first_name = user.first_name

        if not last_name and hasattr(user, "last_name"):
            last_name = user.last_name

    # If initials are not provided, create them from the first and last name.
    if not initials:
        # A space keeps the initials from reading as a word or name, such as "A L" rather than "AL".
        initials = " ".join(name[:1] for name in (first_name, last_name) if name).upper()
        if not initials:
            gravatar_default = "mp"

    size = int(size or 25)

    # Get the gravatar url, at twice the displayed size so it stays sharp on high resolution screens.
    profile_url = get_avatar_url(
        context,
        size=size * 2,
        user=user,
        email=email,
        default=gravatar_default,
    )

    return {
        "initials": initials or "",
        "profile_url": profile_url,
        "title": f"{first_name} {last_name}".strip(),
        "size": size,
        "font_size": round(size * 0.4),
        "class_name": class_name,
    }
