from .permissions import is_admin


class OwnerScopedMixin:
    """
    Employees only ever see their own rows; administrators see everything.
    Set `owner_field` to the ORM path that leads to the owning User,
    e.g. "employee__user" for models with an `employee` foreign key.
    Put this mixin BEFORE the DRF viewset class.
    """

    owner_field = "employee__user"

    def get_queryset(self):
        queryset = super().get_queryset()
        if is_admin(self.request.user):
            return queryset
        return queryset.filter(**{self.owner_field: self.request.user})
