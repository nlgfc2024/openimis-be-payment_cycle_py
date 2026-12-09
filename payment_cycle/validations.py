import datetime

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from core.validation import ObjectExistsValidationMixin, UniqueCodeValidationMixin, BaseModelValidation
from core.validation.stringFieldValidationMixin import StringFieldValidationMixin
from payment_cycle.models import PaymentCycle


class PaymentCycleValidation(BaseModelValidation,
                             UniqueCodeValidationMixin,
                             ObjectExistsValidationMixin,
                             StringFieldValidationMixin):
    OBJECT_TYPE = PaymentCycle

    @classmethod
    def validate_create(cls, user, **data):
        cls.validate_unique_code_name(data.get('code', None))
        cls.validate_date_range(data.get('start_date'), data.get('end_date'))

    @classmethod
    def validate_update(cls, user, **data):
        cls.validate_object_exists(data.get('id', None))
        code = data.get('code', None)
        id_ = data.get('id', None)

        if code:
            cls.validate_unique_code_name(code, id_)

        current = PaymentCycle.objects.filter(id=id_).first()
        cls.validate_date_range(
            data.get('start_date') or getattr(current, 'start_date', None),
            data.get('end_date') or getattr(current, 'end_date', None),
        )

    @classmethod
    def validate_date_range(cls, start_date, end_date):
        start_date, end_date = _to_date(start_date), _to_date(end_date)
        if start_date and end_date and end_date < start_date:
            raise ValidationError(_("payment_cycle.validation.payment_cycle.end_date_before_start_date"))


def _to_date(value):
    if isinstance(value, str):
        return datetime.date.fromisoformat(value[:10])
    if isinstance(value, datetime.datetime):
        return value.date()
    return value


def validate_payment_cycle_unique_code(code, uuid=None):
    try:
        PaymentCycleValidation().validate_unique_code_name(code, uuid)
        return []
    except ValidationError:
        return [{"message": _("payment_cycle.validation.payment_cycle.code_exists" % {  # noqa: F504
            'code': code
        })}]


def validate_payment_cycle_whitespace_code(code, uuid=None):
    try:
        PaymentCycleValidation().validate_empty_string(code)
        PaymentCycleValidation().validate_string_whitespace_end(code)
        PaymentCycleValidation().validate_string_whitespace_start(code)
        return []
    except ValidationError:
        return [{"message": _("payment_cycle.validation.payment_cycle.code_whitespace")}]
