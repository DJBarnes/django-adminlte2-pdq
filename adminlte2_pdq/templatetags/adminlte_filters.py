"""
Django AdminLTE2 Template Filters

Various filters that can be used to work with a django form to add missing
attributes that the user would like the form fields to have.
"""

# System Imports.
import functools
import json
import operator
from collections.abc import Callable, Mapping
from decimal import Decimal
from typing import Any, Concatenate, Literal, ParamSpec, TypeVar

# Third-Party Imports.
from django import template
from django.forms import BoundField


# Template tag registration.
register = template.Library()

# A form field filter's other arguments, and its result.
FilterArgs = ParamSpec("FilterArgs")
FilterResult = TypeVar("FilterResult")
# A dict_get filter's keys and values.
Key = TypeVar("Key")
Value = TypeVar("Value")
# A number or text for an HTML attribute, such as min or max.
AttributeValue = int | float | str


def renders_nothing_for_missing_field(
    filter_function: Callable[Concatenate[BoundField, FilterArgs], FilterResult],
) -> Callable[Concatenate[BoundField | Literal[""] | None, FilterArgs], FilterResult | str]:
    """Make a form field filter return an empty string, which renders nothing, when it gets no field.

    A template that asks for a field the form doesn't have, such as ``{{ form.email|with_class:"form-control" }}``
    on a form without an ``email`` field, gets an empty string from Django's template engine instead of a field. A
    variable can also be ``None``. Either way, the filter returns an empty string, so the page renders nothing for
    the field, the same as ``{{ form.email }}`` without a filter, instead of failing with an ``AttributeError``.
    Chained filters pass the empty string along.
    """

    @functools.wraps(filter_function)
    def wrapper(
        field: BoundField | Literal[""] | None, *args: FilterArgs.args, **kwargs: FilterArgs.kwargs
    ) -> FilterResult | str:
        # No field: Django's empty string for a missing variable, or None.
        if field is None or field == "":
            return ""
        return filter_function(field, *args, **kwargs)

    return wrapper


@register.filter("fieldtype")
@renders_nothing_for_missing_field
def fieldtype(field: BoundField) -> str:
    """
    Get the class name of a form field's widget, such as "TextInput" or "CheckboxInput".

    :param field: Form Field to get the type of.
    :return: Class name of the field's widget.
    """

    return field.field.widget.__class__.__name__


@register.filter("with_attrs")
@renders_nothing_for_missing_field
def with_attrs(field: BoundField, attrs_as_json: str | None = None) -> BoundField:
    """
    Add generic attributes to a form field and return the form field so filters can be chained.

    :param field: Form field to add attributes to.
    :param attrs_as_json: The attrs to add to the field, as a JSON object string. Required.
    :return: Field that was passed in with attrs added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_attrs:'{"attribute-1":"value-1", "attribute-2":"value-2"}' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="text" name="field" attribute-1="value-1" attribute-2="value-2" id="id_field" />
    """

    attrs_as_json = attrs_as_json or "{}"
    attrs = field.field.widget.attrs
    data_attrs = json.loads(attrs_as_json)
    for key, value in data_attrs.items():
        attrs[f"{key}"] = value
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}
    return field


@register.filter("with_class")
@renders_nothing_for_missing_field
def with_class(field: BoundField, class_name: str = "") -> BoundField:
    """
    Add a class attribute to a form field and return the form field so filters can be chained.

    :param field: Form field to add attributes to.
    :param class_name: Class name, or space-separated class names, to add to the field. A class the field already has
        isn't added again. Defaults to blank string, which adds nothing.
    :return: Field that was passed in with classes added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_class:'my-added-class' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="text" name="field" class="my-added-class" id="id_field" />
    """

    attrs = field.field.widget.attrs
    class_list = attrs.get("class", "").split()
    # Add each class once, so a field rendered twice doesn't get its classes twice. A blank class_name adds nothing.
    for name in str(class_name).split():
        if name not in class_list:
            class_list.append(name)
    if class_list:
        attrs["class"] = " ".join(class_list)
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}
    return field


@register.filter("with_data")
@renders_nothing_for_missing_field
def with_data(field: BoundField, data_attrs_json: str | None = None) -> BoundField:
    """
    Add data attributes to a form field and return the form field so filters can be chained.

    :param field: Form field to add data attributes to.
    :param data_attrs_json: The data fields to add, as a JSON object string. Required.
    :return: Field that was passed in with data attributes added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_data:'{"attribute-1":"value-1", "attribute-2":"value-2"}' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input
            type="text"
            name="field"
            data-attribute-1="value-1"
            data-attribute-2="value-2"
            id="id_field"
        />
    """

    data_attrs_json = data_attrs_json or "{}"
    attrs = field.field.widget.attrs
    data_attrs = json.loads(data_attrs_json)
    for key, value in data_attrs.items():
        attrs[f"data-{key}"] = value
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}
    return field


@register.filter("with_placeholder")
@renders_nothing_for_missing_field
def with_placeholder(field: BoundField, placeholder: str | None = None) -> BoundField:
    """
    Add placeholder to a form field and return the form field so filters can be chained.

    :param field: Form field to add placeholder to.
    :param placeholder: Placeholder text to use. Defaults to fields label if nothing provided.
    :return: Field that was passed in with placeholder added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_placeholder:'My Placeholder Text' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input
            type="text"
            name="field"
            placeholder="My Placeholder Text"
            id="id_field"
        />
    """

    # Default placeholder to field.label if the widget does not already have
    # a placeholder, and a value was not sent to the method.
    # Assume that if a value for placeholder was sent in, we are using it.
    if not placeholder and "placeholder" not in field.field.widget.attrs:
        placeholder = field.label

    if placeholder:
        attrs = field.field.widget.attrs
        attrs["placeholder"] = placeholder
        field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_list")
@renders_nothing_for_missing_field
def with_list(field: BoundField, name: str | None = None) -> BoundField:
    """
    Add list attribute to a form field and return the form field so filters can be chained.
    This will not automatically create the datalist elements. It will only add
    the list attribute to the element with name provided.

    :param field: Form field to add attributes to.
    :param name: The datalist name.
     Defaults to '_list' appended to end of field name.
    :return: Field that was passed in with list attribute added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_list:"my_awesome_list" }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="text" name="field" list="my_awesome_list" id="id_field" />

    """
    if name is None:
        name = f"{field.name}_list"

    attrs = field.field.widget.attrs
    attrs["list"] = name
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_pattern")
@renders_nothing_for_missing_field
def with_pattern(field: BoundField, pattern: str | None = None) -> BoundField:
    """
    Add pattern to a form field and return the form field so filters can be chained.
    Unfortunately, the Django template engine can't handle parsing a string
    regex passed to this filter. Therefore, the regex string needs to be stored
    in a variable that can be sent to the filter.

    NOTE: The default regex in this method is written as a regular string and
    not a raw string (regex with r prefix) so that the documentation will match.
    This docstring can not contain a single backslash as python will think it
    is invalid syntax and raise a warning.

    :param field: Form field to add attributes to.
    :param pattern: The JavaScript regex pattern to use.
     Defaults to "\\([0-9]{3}\\) [0-9]{3}-[0-9]{4}" if value not passed.
    :return: Field that was passed in with pattern attribute added.

    Example::

        # Assuming the field has a property called pattern with a string value
        # that is the needed regex: "\\([0-9]{3}\\) [0-9]{3}-[0-9]{4}"
        # We can send that variable to the filter.

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_pattern:field.pattern }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="tel" name="field" pattern="[0-9]{3}-[0-9]{3}-[0-9]{4}" id="id_field" />
    """
    if pattern is None:
        pattern = "\\([0-9]{3}\\) [0-9]{3}-[0-9]{4}"

    attrs = field.field.widget.attrs
    attrs["pattern"] = pattern
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_inputmask")
@renders_nothing_for_missing_field
def with_inputmask(field: BoundField, inputmask: str | None = None) -> BoundField:
    """
    Add inputmask to a form field and return the form field so filters can be chained.
    Depending on the complexity of inputmask, the Django template engine may
    not be able to handle parsing the mask. If this is the case, the inputmask
    will need to be stored in a variable where the variable can be sent to the
    filter.

    :param field: Form field to add attributes to.
    :param inputmask: The inputmask pattern to use.
     Defaults to "(999) 999-9999" if value not passed.
    :return: Field that was passed in with a inputmask data attribute added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_inputmask:'(999) 999-9999' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="tel" name="field" data-inputmask="'mask':'(999) 999-9999'" id="id_field" />
    """
    if inputmask is None:
        inputmask = "(999) 999-9999"

    attrs = field.field.widget.attrs
    attrs["data-inputmask"] = f"'mask':'{inputmask}'"
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_min")
@renders_nothing_for_missing_field
def with_min(field: BoundField, min_val: AttributeValue | None = None) -> BoundField:
    """
    Add min attribute to a form field and return the form field so filters can be chained.

    :param field: Form field to add attributes to.
    :param min_val: The min value to use.
     Defaults to 0 if value not passed.
    :return: Field that was passed in with min attribute added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_min:5 }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="range" name="field" min="5" id="id_field" />
    """

    if min_val is None:
        min_val = 0

    attrs = field.field.widget.attrs
    attrs["min"] = min_val
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_max")
@renders_nothing_for_missing_field
def with_max(field: BoundField, max_val: AttributeValue | None = None) -> BoundField:
    """
    Add max attribute to a form field and return the form field so filters can be chained.

    :param field: Form field to add attributes to.
    :param max_val: The max value to use.
     Defaults to 100 if value not passed.
    :return: Field that was passed in with max attribute added.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_max:9 }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="range" name="field" max="9" id="id_field" />
    """

    if max_val is None:
        max_val = 100

    attrs = field.field.widget.attrs
    attrs["max"] = max_val
    field.field.widget.attrs = {**field.field.widget.attrs, **attrs}

    return field


@register.filter("with_input_type")
@renders_nothing_for_missing_field
def with_input_type(field: BoundField, new_type: str) -> BoundField:
    """
    Change widget input_type to passed value.

    :param field: Form field to change type on.
    :param new_type: New HTML type that the field should have.
    :return: Field that was passed in with input_type changed to passed value.

    Example::

        {% load adminlte_filters %}
        {% for field in form %}
            {{ field|with_input_type:'date' }}
        {% endfor %}

        Which will update the form field to look like the following:

        <input type="date" name="field" id="id_field" />
    """

    field.field.widget.input_type = new_type
    return field


@register.filter("dir")
def directory(field: object) -> list[str]:
    """
    Return the result of calling dir on an object.

    :param field: Form field to run dir on.
    :return: dir of the field passed in.
    """

    return dir(field)


@register.filter("dictionary")
def dictionary(field: object) -> dict[str, Any]:
    """
    Return the result of calling __dict__ on an object.

    :param field: Form field to run __dict__ on.
    :return: __dict__ of the field passed in.
    """

    return field.__dict__


@register.filter("unsnake")
def unsnake(field: object) -> str:
    """
    Return a string that converts underscore to spaces and capitalizes first letter.

    :param field: Form field to unsnake.
    :return: unsnaked string of the field passed in.
    """

    return str(field).replace("_", " ").capitalize()


@register.filter("unslugify")
def unslugify(field: object) -> str:
    """
    Return a string that converts dash to spaces and capitalizes first letter.

    :param field: Form field to unslugify.
    :return: unslugified string of the field passed in.
    """

    return str(field).replace("-", " ").capitalize()


@register.filter(name="dict_get")
def dict_get(dict_instance: Mapping[Key, Value], key: Key) -> Value | None:
    """
    Return value for a dict key or None if key does not exist.

    :param dict_instance: Dictionary to retrieve the value from with `get`.
    :param key: Key to use when attempting to `get` the value.
    :return: Value for the dict key or None if key does not exist.
    """
    return dict_instance.get(key, None)


def _as_number(value: object) -> int | float | Decimal:
    """A number as it is, or a string of a number as an int, or a float if it has a decimal point or an exponent.

    Raises ValueError or TypeError for any other value.
    """
    if isinstance(value, (int, float, Decimal)):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return float(value)
    raise TypeError(f"{value!r} is not a number.")


def _as_numbers(a: object, b: object) -> tuple[int | float | Decimal, int | float | Decimal]:
    """Both values as numbers (see _as_number). When either one is a Decimal, such as a DecimalField's value, both are,
    because Python doesn't mix a Decimal with a float: a string becomes the Decimal it spells, and a float the Decimal
    of its text, so 1.07 is Decimal("1.07").
    """
    first, second = _as_number(a), _as_number(b)
    if not isinstance(first, Decimal) and not isinstance(second, Decimal):
        return first, second

    def as_decimal(value: object, number: int | float | Decimal) -> Decimal:
        if isinstance(number, Decimal):
            return number
        return Decimal(value if isinstance(value, str) else str(number))

    return as_decimal(a, first), as_decimal(b, second)


def _arithmetic(operation: Callable[[Any, Any], object], a: object, b: object) -> object:
    """Apply the operation the way Django's add filter does: to the values as numbers, then to the values as they are,
    and an empty string when both fail, such as for a value that isn't a number or a division by zero.

    A template can't catch an exception, so a filter that raises makes the whole page fail.
    """
    try:
        return operation(*_as_numbers(a, b))
    except (ArithmeticError, TypeError, ValueError):
        try:
            return operation(a, b)
        except Exception:
            return ""


@register.filter(name="multiply")
def multiply(a: object, b: object) -> object:
    """
    Return result of multiplying two values, the way Django's add filter adds them.

    Numbers and strings of numbers are multiplied as numbers. Other values are multiplied with python's `*` operator,
    such as a string repeated a number of times. Returns an empty string when that fails too.

    :param a: First value in multiplication operation.
    :param b: Second value in multiplication operation.
    :return: Result of the multiplication operation, or an empty string.
    """
    return _arithmetic(operator.mul, a, b)


@register.filter(name="divide")
def divide(a: object, b: object) -> object:
    """
    Return result of dividing the first value by the second, the way Django's add filter adds them.

    Numbers and strings of numbers are divided as numbers, with python's `/` operator. Returns an empty string for other
    values and for division by zero.

    :param a: Dividend in the division operation.
    :param b: Divisor in the division operation.
    :return: Result of the division operation, or an empty string.
    """
    return _arithmetic(operator.truediv, a, b)


@register.filter(name="modulo")
def modulo(a: object, b: object) -> object:
    """
    Return remainder after dividing the first value by the second, the way Django's add filter adds them.

    Numbers and strings of numbers use python's `%` operator as numbers. Other values use it as they are, such as a
    string with a `%s` placeholder. Returns an empty string when that fails too, and for a second value of zero.

    :param a: Dividend in the modulo operation.
    :param b: Divisor in the modulo operation.
    :return: Result of the modulo operation, or an empty string.
    """
    return _arithmetic(operator.mod, a, b)
