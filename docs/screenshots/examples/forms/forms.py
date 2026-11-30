from django import forms


class PhoneForm(forms.Form):
    """Sample Form with phone field type"""

    sample_phone = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["sample_phone"].phone_info = {
            "pattern": r"\([0-9]{3}\) [0-9]{3}-[0-9]{4}",
            "inputmask": "(999) 999-9999",
        }


class RangeForm(forms.Form):
    """Sample Form with range field type"""

    sample_range = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["sample_range"].range_min_max = {"min": 5, "max": 9}


class ColorForm(forms.Form):
    """Sample Form with color field type"""

    sample_color = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["sample_color"].is_color = True


class DatalistForm(forms.Form):
    """Sample Form with a datalist on a text field"""

    sample_text = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["sample_text"].datalist = {
            "name": "my_fancy_datalist",
            "data": [
                "My First Option",
                "My Final Option",
            ],
        }


class RangeDatalistForm(forms.Form):
    """Sample Form with range field type and tick marks"""

    sample_range = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["sample_range"].range_min_max = {"min": 5, "max": 9}
        self["sample_range"].datalist = {
            "name": "my_fancy_datalist",
            "data": [5, 7, 9],
        }


class EventForm(forms.Form):
    """Sample Form with date, time, and date and time fields"""

    starts = forms.DateTimeField()
    day = forms.DateField()
    doors_open = forms.TimeField()


class ProfileForm(forms.Form):
    """Sample Form with required and optional fields"""

    name = forms.CharField()
    email = forms.EmailField()
    nickname = forms.CharField(required=False)


class SignupForm(forms.Form):
    """Sample Form with field errors and an error for the whole form"""

    username = forms.CharField()
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    password_again = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password") != cleaned_data.get("password_again"):
            raise forms.ValidationError("The passwords don't match.")
        return cleaned_data
