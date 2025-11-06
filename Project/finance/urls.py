from django.urls import path
from . import views

app_name = "finance"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("expenses/", views.expense_list, name="expense_list"),
    path("budgets/", views.budget_list, name="budget_list"),
    path("categories/", views.category_manage, name="category_manage"),
    path("import/", views.import_csv, name="import_csv"),
    path("export/", views.export_csv, name="export_csv"),
    path("signup/", views.signup, name="signup"),
    path("logout/", views.logout_view, name="logout"),
]
