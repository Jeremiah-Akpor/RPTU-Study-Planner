
from django import forms
from django.utils.translation import gettext_lazy as _
from unfold.widgets import UnfoldAdminSelectWidget, UnfoldAdminIntegerFieldWidget, UnfoldBooleanSwitchWidget

from django.utils.translation import get_language

# --- SELECTOR ROW FORM + FACTORY --------------------------------------------

FIELD_META = {
    "module.area": {
        "type": "enum",
        "choices_en": [
            ("CORE", "Core"),
            ("VERT", "Specialization"),
            ("ERG", "Supplement"),
            ("THESIS", "Thesis"),
        ],
        "choices_de": [
            ("CORE", "Kern"),
            ("VERT", "Vertiefung"),
            ("ERG", "Ergänzung"),
            ("THESIS", "Abschlussarbeit"),
        ],
    },
    "module.type": {
        "type": "enum",
        "choices_en": [
            ("VORLESUNG", "Lecture"),
            ("PROJEKT", "Project"),
            ("SEMINAR", "Seminar"),
            ("THESIS", "Thesis"),
            ("PRAKTIKUM", "Lab/Practical"),
            ("SONSTIGES", "Other"),
        ],
        "choices_de": [
            ("VORLESUNG", "Vorlesung"),
            ("PROJEKT", "Projekt"),
            ("SEMINAR", "Seminar"),
            ("THESIS", "Abschlussarbeit"),
            ("PRAKTIKUM", "Praktikum"),
            ("SONSTIGES", "Sonstiges"),
        ],
    },
    "module.status": {
        "type": "enum",
        "choices_en": [
            ("active", "Active"),
            ("deprecated", "Deprecated"),
            ("hidden", "Hidden"),
        ],
        "choices_de": [
            ("active", "Aktiv"),
            ("deprecated", "Veraltet"),
            ("hidden", "Versteckt"),
        ],
    },
    "module.offered_in": {
        "type": "enum",
        "choices_en": [("WS", "Winter"), ("SS", "Summer"), ("WS/SS", "Both")],
        "choices_de": [("WS", "Winter"), ("SS", "Sommer"), ("WS/SS", "Beide")],
    },
    "module.language": {
        "type": "enum",
        "choices_en": [("DE", "German"), ("EN", "English"), ("DE/EN", "Both")],
        "choices_de": [("DE", "Deutsch"), ("EN", "Englisch"), ("DE/EN", "Beide")],
    },
    "module.credit_points": {"type": "number"},
    "spec.role": {
        "type": "enum",
        "choices_en": [("VERT", "Specialization"), ("ERG", "Supplement")],
        "choices_de": [("VERT", "Vertiefung"), ("ERG", "Ergänzung")],
    },
    "spec.kind": {
        "type": "enum",
        "choices_en": [
            ("LECTURE", "Lecture"),
            ("PROJECT", "Project"),
            ("SEMINAR", "Seminar"),
            ("OTHER", "Other"),
        ],
        "choices_de": [
            ("LECTURE", "Vorlesung"),
            ("PROJECT", "Projekt"),
            ("SEMINAR", "Seminar"),
            ("OTHER", "Sonstiges"),
        ],
    },
    "denylist": {"type": "boolean"},
}

# Supported operators per field type.
OPS_ENUM = [
    ("=", "="),
    ("!=", "!="),
    ("in", "in"),
    ("not_in", "not in"),
]
OPS_NUM = [
    ("=", "="),
    ("!=", "!="),
    (">", ">"),
    (">=", ">="),
    ("<", "<"),
    ("<=", "<="),
    ("between", "between"),
]
OPS_BOOL = [("is", "is")]


def localized_choices(field_key, language_code):
    """
    Return localized enum choices for a given field key.

    Parameters
    ----------
    field_key : str
        One of the keys in FIELD_META (e.g. "module.area").
    language_code : str
        Current language code, used to choose between *_en and *_de lists.

    Returns
    -------
    list[tuple[str, str]]
        List of (value, label) pairs appropriate for the language.
    """
    meta = FIELD_META[field_key]
    if meta["type"] != "enum":
        return []
    return (
        meta["choices_de"]
        if str(language_code).lower().startswith("de")
        else meta["choices_en"]
    )


class CustomSelectorRowForm(forms.Form):
    """
    A single selector row in the "Custom Selector" UI.

    Fields
    ------
    - field: which metadata field to filter on (e.g. module.area).
    - op: operator (e.g. '=', 'in', 'between').
    - value_*: different storage fields depending on type/op
      (enum single, enum multi, number, number range, boolean).

    The `clean()` method normalizes all of these into a single `__filter__`
    dict on `cleaned_data`:

        {"field": ..., "op": ..., "value": ...}

    which is then used by `rows_to_filters()` to build the filter list.
    """

    field = forms.ChoiceField(widget=UnfoldAdminSelectWidget())
    op = forms.ChoiceField(widget=UnfoldAdminSelectWidget())

    # value inputs (render conditionally)
    value_enum_single = forms.ChoiceField(
        required=False,
        widget=UnfoldAdminSelectWidget(),
    )
    value_enum_multi = forms.MultipleChoiceField(
        required=False,
        widget=UnfoldAdminSelectWidget(attrs={"multiple": "multiple"}),
    )
    value_number = forms.FloatField(
        required=False,
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    value_number_min = forms.FloatField(
        required=False,
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    value_number_max = forms.FloatField(
        required=False,
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    value_boolean = forms.BooleanField(
        required=False,
        widget=UnfoldBooleanSwitchWidget(),
    )

    def __init__(self, *args, **kwargs):
        """
        Initialize the row with proper field choices and operator/value
        widgets based on the selected field type.
        """
        language_code = kwargs.pop("language_code", "en")
        super().__init__(*args, **kwargs)

        # Populate field choices (what appears in the "Field" select).
        display = [
            ("module.area", _("Module area")),
            ("module.type", _("Module type")),
            ("module.status", _("Module status")),
            ("module.offered_in", _("Offered in")),
            ("module.language", _("Language")),
            ("module.credit_points", _("Credit points")),
            ("spec.role", _("Spec role")),
            ("spec.kind", _("Spec kind")),
            ("denylist", _("Denylist")),
        ]
        self.fields["field"].choices = display

        # If initial/POST has a field, adapt ops and enum choices.
        fkey = self.data.get(self.add_prefix("field")) or self.initial.get("field")
        if fkey in FIELD_META:
            ftype = FIELD_META[fkey]["type"]
            if ftype == "enum":
                self.fields["op"].choices = OPS_ENUM
                ch = localized_choices(fkey, language_code)
                self.fields["value_enum_single"].choices = ch
                self.fields["value_enum_multi"].choices = ch
            elif ftype == "number":
                self.fields["op"].choices = OPS_NUM
            elif ftype == "boolean":
                self.fields["op"].choices = OPS_BOOL

    def clean(self):
        """
        Validate one selector row and build a normalized `__filter__` dict.

        The `__filter__` entry is used by `rows_to_filters()` to assemble
        the final filters list for a Metric.
        """
        cleaned = super().clean()
        fkey = cleaned.get("field")
        op = cleaned.get("op")
        if not fkey or fkey not in FIELD_META:
            raise forms.ValidationError(_("Invalid field."))
        ftype = FIELD_META[fkey]["type"]

        # Build normalized value based on type/op.
        if ftype == "enum":
            if op in ("in", "not_in"):
                vals = cleaned.get("value_enum_multi") or []
                if not vals:
                    raise forms.ValidationError(_("Select at least one value."))
                value = list(vals)
            elif op in ("=", "!="):
                val = cleaned.get("value_enum_single")
                if not val:
                    raise forms.ValidationError(_("Select a value."))
                value = val
            else:
                raise forms.ValidationError(_("Invalid operator for enum field."))
        elif ftype == "number":
            if op == "between":
                vmin = cleaned.get("value_number_min")
                vmax = cleaned.get("value_number_max")
                if vmin is None or vmax is None:
                    raise forms.ValidationError(_("Provide both min and max."))
                if vmin > vmax:
                    raise forms.ValidationError(_("Min cannot be greater than max."))
                value = [vmin, vmax]
            else:
                v = cleaned.get("value_number")
                if v is None:
                    raise forms.ValidationError(_("Provide a number."))
                value = v
        elif ftype == "boolean":
            if op != "is":
                raise forms.ValidationError(_("Invalid operator for boolean field."))
            value = bool(cleaned.get("value_boolean"))
        else:
            raise forms.ValidationError(_("Unsupported field type."))

        # Store normalized filter dict for later consumption.
        cleaned["__filter__"] = {"field": fkey, "op": op, "value": value}
        return cleaned


def make_selector_formset(prefix, language_code="en", data=None, initial=None):
    """
    Construct a non-model formset for selector rows.

    Parameters
    ----------
    prefix : str
        The nested prefix, e.g. "metrics-0-selector".
    language_code : str
        Used to localize enum choices in row forms.
    data : QueryDict | dict | None
        POST data for binding (optional).
    initial : list[dict] | None
        Initial form data for GET/hydration (optional).

    Returns
    -------
    FormSet[CustomSelectorRowForm]
        A standard Django formset for selector rows.
    """
    FS = forms.formset_factory(CustomSelectorRowForm, extra=0, can_delete=True)
    return FS(
        data=data,
        initial=initial,
        prefix=prefix,
        form_kwargs={"language_code": language_code},
    )


# --- Helpers for hydration / serialization (unit-testable) -------------------


def filters_to_rows(filters, language_code="en"):
    """
    Convert JSON filters into initial data for CustomSelectorRowForm.

    Parameters
    ----------
    filters : list[dict]
        List of filters with shape {"field": ..., "op": ..., "value": ...}.
    language_code : str
        Unused here but kept for symmetry / future extension.

    Returns
    -------
    list[dict]
        List of dictionaries suitable for `initial=` of the formset.
    """
    initial = []
    for f in filters or []:
        row = {"field": f.get("field"), "op": f.get("op")}
        meta = FIELD_META.get(f.get("field"), {})
        ftype = meta.get("type")
        val = f.get("value")
        if ftype == "enum":
            if f.get("op") in ("in", "not_in"):
                row["value_enum_multi"] = (
                    val if isinstance(val, (list, tuple)) else [val]
                )
            else:
                row["value_enum_single"] = val
        elif ftype == "number":
            if (
                f.get("op") == "between"
                and isinstance(val, (list, tuple))
                and len(val) == 2
            ):
                row["value_number_min"], row["value_number_max"] = val[0], val[1]
            else:
                row["value_number"] = val
        elif ftype == "boolean":
            row["value_boolean"] = bool(val)
        initial.append(row)
    return initial


def rows_to_filters(formset):
    """
    Convert a validated selector-row formset into a filters list.

    Parameters
    ----------
    formset : FormSet[CustomSelectorRowForm]
        A formset that has already been `.is_valid()`-ated.

    Returns
    -------
    list[dict]
        Normalized filters of the form {"field": ..., "op": ..., "value": ...},
        one per non-deleted, non-empty row.
    """
    out = []
    for form in formset.forms:
        data = getattr(form, "cleaned_data", None) or {}

        # Skip forms with no data at all.
        if not data:
            continue

        # Skip deleted rows.
        if data.get("DELETE"):
            continue

        # Only include rows where CustomSelectorRowForm.clean()
        # actually built a __filter__ dict.
        flt = data.get("__filter__")
        if flt:
            out.append(flt)

    return out
