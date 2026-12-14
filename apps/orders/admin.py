from django.contrib import admin, messages
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import (
    ChoicesDropdownFilter,
    RangeDateFilter,
    RangeNumericFilter,
)
from unfold.decorators import action, display
from unfold.enums import ActionVariant

from apps.core.admin import DANGER, INFO, SUCCESS, WARNING, initials, toman
from apps.core.exceptions import DomainError

from . import services
from .models import Cart, CartItem, Order, OrderItem

ORDER_STATUS_LABELS = {
    Order.Status.PENDING_PAYMENT: WARNING,
    Order.Status.PAID: INFO,
    Order.Status.PROCESSING: INFO,
    Order.Status.COMPLETED: SUCCESS,
    Order.Status.CANCELLED: DANGER,
    Order.Status.FAILED: DANGER,
    Order.Status.REFUNDED: DANGER,
}


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    verbose_name_plural = _("items — enter redeem codes here before marking the order delivered")
    fields = [
        "title",
        "variant_label",
        "quantity",
        "unit_price",
        "line_total",
        "delivered_code",
        "delivered_at",
    ]
    readonly_fields = ["title", "variant_label", "quantity", "unit_price", "line_total", "delivered_at"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    """Staff back office: enter redeem codes on each line, then use "Mark as delivered"."""

    list_display = [
        "number",
        "customer",
        "status_label",
        "item_count",
        "amount",
        "payment_method",
        "created_at",
    ]
    list_filter = [
        ("status", ChoicesDropdownFilter),
        ("payment_method", ChoicesDropdownFilter),
        ("total", RangeNumericFilter),
        ("created_at", RangeDateFilter),
    ]
    list_filter_submit = True
    list_select_related = ["user"]
    search_fields = ["number", "user__phone", "user__username", "game_account_username"]
    date_hierarchy = "created_at"
    readonly_fields = [
        "number",
        "user",
        "payment_method",
        "subtotal",
        "discount",
        "total",
        "game_account",
        "game_account_category_display",
        "game_account_title",
        "game_account_username",
        "game_account_password",
        "game_account_backup_code_display",
        "paid_at",
        "completed_at",
        "created_at",
        "updated_at",
    ]
    fieldsets = (
        (None, {"fields": (("number", "status"), "user", "staff_note")}),
        (_("Amounts"), {"classes": ["tab"], "fields": (("subtotal", "discount", "total"), "payment_method")}),
        (
            _("Game account"),
            {
                "classes": ["tab"],
                "fields": (
                    ("game_account", "game_account_category_display"),
                    ("game_account_title", "game_account_username"),
                    ("game_account_password", "game_account_backup_code_display"),
                ),
            },
        ),
        (
            _("Timeline"),
            {"classes": ["tab"], "fields": (("created_at", "updated_at"), ("paid_at", "completed_at"))},
        ),
    )
    inlines = [OrderItemInline]
    actions = ["mark_processing", "mark_delivered", "cancel_and_refund"]
    actions_detail = ["start_processing", "deliver", "cancel_detail"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(line_count=Count("items"))

    def has_add_permission(self, request):
        return False

    # ---- columns
    @display(description="Customer", header=True, ordering="user__username")
    def customer(self, obj: Order):
        name = obj.user.display_name
        return [name, obj.user.phone, initials(name)]

    @display(description="Status", label=ORDER_STATUS_LABELS, ordering="status")
    def status_label(self, obj: Order):
        return obj.status, obj.get_status_display()

    @admin.display(description="Items", ordering="line_count")
    def item_count(self, obj: Order) -> int:
        return obj.line_count

    @admin.display(description="Total", ordering="total")
    def amount(self, obj: Order) -> str:
        return toman(obj.total)

    @admin.display(description="Account Category")
    def game_account_category_display(self, obj: Order) -> str:
        from apps.accounts.models import GameAccount

        code = obj.game_account_category or (obj.game_account.category if obj.game_account else "")
        if not code:
            return "—"
        try:
            return str(GameAccount.Category(code).label)
        except ValueError:
            return code

    @admin.display(description="Password / Secret")
    def game_account_password(self, obj: Order) -> str:
        if obj.game_account and obj.game_account.password:
            return obj.game_account.password
        return "— (بدون رمز / فقط آیدی)"

    @admin.display(description="Backup Code (PSN)")
    def game_account_backup_code_display(self, obj: Order) -> str:
        code = obj.game_account_backup_code or (obj.game_account.backup_code if obj.game_account else "")
        return code if code else "—"

    # ---- bulk actions
    @action(description=_("تغییر وضعیت به در حال انجام"), icon="pending_actions", permissions=["change"])
    def mark_processing(self, request, queryset):
        count = 0
        for order in queryset:
            services.mark_order_processing(order)
            count += 1
        self.message_user(request, _("%(count)d سفارش به وضعیت «در حال انجام» تغییر یافت.") % {"count": count})

    @action(description=_("تغییر وضعیت به انجام شده (تکمیل)"), icon="task_alt", permissions=["change"])
    def mark_delivered(self, request, queryset):
        count = 0
        for order in queryset:
            try:
                services.complete_order(order)
                count += 1
            except Exception as error:
                self.message_user(request, f"{order.number}: {error}", level=messages.ERROR)
        self.message_user(request, _("%(count)d سفارش به وضعیت «انجام شده» تغییر یافت.") % {"count": count})

    @action(
        description=_("کنسل کردن سفارش و بازگشت وجه به حساب کاربر"),
        icon="cancel",
        variant=ActionVariant.DANGER,
        permissions=["change"],
    )
    def cancel_and_refund(self, request, queryset):
        count = 0
        for order in queryset:
            try:
                services.cancel_order_by_admin(order)
                count += 1
            except Exception as error:
                self.message_user(request, f"{order.number}: {error}", level=messages.ERROR)
        self.message_user(
            request,
            _("%(count)d سفارش لغو و در صورت پرداخت، مبلغ به کیف پول کاربر بازگردانده شد.") % {"count": count},
        )

    # ---- detail actions
    @action(description=_("در حال انجام"), icon="pending_actions", permissions=["change"])
    def start_processing(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        services.mark_order_processing(order)
        self.message_user(request, _("سفارش به وضعیت «در حال انجام» تغییر یافت و نوتیفیکیشن برای کاربر ارسال شد."))
        return redirect(reverse("admin:orders_order_change", args=[object_id]))

    @action(
        description=_("انجام شده (تکمیل)"),
        icon="task_alt",
        variant=ActionVariant.SUCCESS,
        permissions=["change"],
    )
    def deliver(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        try:
            services.complete_order(order)
            self.message_user(request, _("سفارش به وضعیت «انجام شده» تغییر یافت و نوتیفیکیشن ارسال شد."))
        except Exception as error:
            self.message_user(request, f"{error}", level=messages.ERROR)
        return redirect(reverse("admin:orders_order_change", args=[object_id]))

    @action(
        description=_("کنسل کردن و بازگشت وجه"),
        icon="cancel",
        variant=ActionVariant.DANGER,
        permissions=["change"],
    )
    def cancel_detail(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        try:
            services.cancel_order_by_admin(order)
            self.message_user(
                request,
                _("سفارش با موفقیت کنسل شد، مبلغ به کیف پول کاربر واریز شد و نوتیفیکیشن ارسال گردید."),
            )
        except Exception as error:
            self.message_user(request, f"{error}", level=messages.ERROR)
        return redirect(reverse("admin:orders_order_change", args=[object_id]))

    def save_model(self, request, obj, form, change):
        if change and "status" in form.changed_data:
            new_status = form.cleaned_data.get("status")
            old_status = Order.objects.get(pk=obj.pk).status
            if new_status != old_status:
                if new_status == Order.Status.PROCESSING:
                    services.mark_order_processing(obj)
                    self.message_user(
                        request,
                        _("سفارش به «در حال انجام» تغییر یافت و نوتیفیکیشن برای کاربر ارسال شد."),
                    )
                    return
                elif new_status == Order.Status.COMPLETED:
                    services.complete_order(obj)
                    self.message_user(
                        request,
                        _("سفارش به «انجام شده» تغییر یافت و نوتیفیکیشن برای کاربر ارسال شد."),
                    )
                    return
                elif new_status in (Order.Status.CANCELLED, Order.Status.REFUNDED):
                    services.cancel_order_by_admin(obj)
                    self.message_user(
                        request,
                        _("سفارش کنسل شد، مبلغ به کیف پول کاربر واریز گردید و نوتیفیکیشن ارسال شد."),
                    )
                    return
        super().save_model(request, obj, form, change)


class CartItemInline(TabularInline):
    model = CartItem
    extra = 0
    autocomplete_fields = ["product"]
    raw_id_fields = ["variant"]


@admin.register(Cart)
class CartAdmin(ModelAdmin):
    list_display = ["user", "lines", "quantity", "updated_at"]
    list_select_related = ["user"]
    search_fields = ["user__phone", "user__username"]
    autocomplete_fields = ["user"]
    inlines = [CartItemInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(line_count=Count("items"), units=Sum("items__quantity"))

    @admin.display(description="Lines", ordering="line_count")
    def lines(self, obj: Cart) -> int:
        return obj.line_count

    @admin.display(description="Units", ordering="units")
    def quantity(self, obj: Cart) -> int:
        return obj.units or 0
