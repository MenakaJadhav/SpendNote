from django.contrib import admin
from django.db.models import Count, Sum
from .models import Category, Expense, Budget


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "user")
    search_fields = ("name", "user__username")
    list_filter = ("user",)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "user", "category", "amount", "description")
    list_filter = ("user", "category", "date")
    search_fields = ("description", "category__name", "user__username")
    date_hierarchy = "date"


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "limit_amount", "start_date", "end_date")
    list_filter = ("user", "category", "start_date")
    search_fields = ("category__name", "user__username")


class FinanceAdminSite(admin.AdminSite):
    site_header = "Finance Admin"
    site_title = "Finance Admin"
    index_title = "Overview"

    def each_context(self, request):
        ctx = super().each_context(request)
        ctx["metrics"] = self.get_metrics()
        return ctx

    def get_metrics(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        return {
            "total_users": User.objects.count(),
            "expenses_per_user": list(
                Expense.objects.values("user__username").annotate(cnt=Count("id")).order_by("-cnt")[:10]
            ),
            "total_expense_amount": Expense.objects.aggregate(total=Sum("amount"))["total"] or 0,
        }


# Optionally, you could use a separate admin site instance; keeping default for simplicity.
