"""Django AdminLTE2 Views"""

# Internal Imports.
from .general import (
    home,
    register,
    sample_form,
    sample1,
    sample2,
)
from .samples import (
    SampleMixinAllowAnonymousAccessView,
    SampleMixinAllowWithoutPermissionsView,
    SampleMixinBothPermissionChecksView,
    SampleMixinLoginRequiredView,
    SampleMixinPermissionRequiredOneView,
    SampleMixinPermissionRequiredView,
    sample_decorator_allow_anonymous_access,
    sample_decorator_allow_without_permissions,
    sample_decorator_both_permission_checks,
    sample_decorator_login_required,
    sample_decorator_permission_required,
    sample_decorator_permission_required_one,
)
from .demo import (
    demo_css,
    demo_css_alerts,
    demo_css_boxes_solid,
    demo_css_boxes_standard,
    demo_css_buttons_basic,
    demo_css_buttons_specialized,
    demo_css_carousels,
    demo_css_forms,
    demo_css_full_span_links,
    demo_css_labels,
    demo_css_modals,
    demo_css_tables,
    demo_css_typography,
    demo_css_ui_general,
    demo_css_widgets,
)
