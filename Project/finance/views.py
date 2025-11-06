from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal

from dateutil import parser as dateparser
from django import forms
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import BudgetForm, CSVUploadForm, ExpenseForm, SignUpForm
from .models import Budget, Category, Expense


class CategoryForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"placeholder": "Category name"}))


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("finance:dashboard")
    else:
        form = SignUpForm()
    return render(request, "finance/signup.html", {"form": form})


@login_required
def dashboard(request):
    today = timezone.now().date()
    month_start = today.replace(day=1)

    expenses_qs = Expense.objects.filter(user=request.user, date__range=(month_start, today))
    total_spent = expenses_qs.aggregate(total=Sum("amount"))["total"] or Decimal("0")

    # Spending by category (current month)
    cat_rows = (
        expenses_qs.values("category__name").order_by("category__name").annotate(total=Sum("amount"))
    )
    cat_labels = [r["category__name"] for r in cat_rows]
    cat_values = [float(r["total"] or 0) for r in cat_rows]

    # Monthly spending trend (last 6 months)
    six_months_ago = (month_start.replace(day=1) - timezone.timedelta(days=180))
    trend_rows = (
        Expense.objects.filter(user=request.user, date__gte=six_months_ago)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    trend_labels = [r["month"].strftime("%Y-%m") for r in trend_rows]
    trend_values = [float(r["total"] or 0) for r in trend_rows]

    # Active budgets and progress
    active_budgets = Budget.objects.filter(user=request.user, start_date__lte=today, end_date__gte=today)
    budgets = []
    for b in active_budgets.select_related("category"):
        spent = (
            Expense.objects.filter(
                user=request.user,
                category=b.category,
                date__range=(b.start_date, b.end_date),
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        pct = float((spent / b.limit_amount) * 100) if b.limit_amount else 0.0
        budgets.append({
            "category": b.category.name,
            "limit": float(b.limit_amount),
            "spent": float(spent),
            "percent": min(100.0, pct),
        })

    ctx = {
        "total_spent": float(total_spent),
        "cat_labels": cat_labels,
        "cat_values": cat_values,
        "trend_labels": trend_labels,
        "trend_values": trend_values,
        "budgets": budgets,
    }
    return render(request, "finance/dashboard.html", ctx)


@login_required
def expense_list(request):
    if request.method == "POST":
        form = ExpenseForm(request.POST, user=request.user)
        if form.is_valid():
            exp: Expense = form.save(commit=False)
            exp.user = request.user
            exp.save()
            messages.success(request, "Expense added.")
            return redirect("finance:expense_list")
    else:
        form = ExpenseForm(user=request.user)

    expenses = Expense.objects.filter(user=request.user).select_related("category").order_by("-date", "-id")[:200]
    return render(request, "finance/expenses.html", {"form": form, "expenses": expenses})


@login_required
def budget_list(request):
    if request.method == "POST":
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            b: Budget = form.save(commit=False)
            b.user = request.user
            b.save()
            messages.success(request, "Budget saved.")
            return redirect("finance:budget_list")
    else:
        form = BudgetForm(user=request.user)

    budgets = Budget.objects.filter(user=request.user).select_related("category").order_by("-start_date")
    # compute progress for display
    today = timezone.now().date()
    enriched = []
    for b in budgets:
        spent = (
            Expense.objects.filter(
                user=request.user,
                category=b.category,
                date__range=(b.start_date, b.end_date),
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        pct = float((spent / b.limit_amount) * 100) if b.limit_amount else 0.0
        enriched.append((b, float(spent), min(100.0, pct), b.start_date <= today <= b.end_date))

    return render(
        request,
        "finance/budgets.html",
        {"form": form, "budget_rows": enriched},
    )


@login_required
def import_csv(request):
    if request.method == "POST":
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data["file"]
            data = f.read().decode("utf-8")
            reader = csv.DictReader(io.StringIO(data))
            required = {"date", "amount", "category", "description"}
            if not required.issubset({c.strip().lower() for c in reader.fieldnames or []}):
                messages.error(request, "CSV must have headers: date, amount, category, description")
                return redirect("finance:import_csv")
            created = 0
            for row in reader:
                try:
                    d = parse_date_flexible(row.get("date"))
                    amt = Decimal(str(row.get("amount", "0")).strip())
                    cat_name = str(row.get("category", "")).strip() or "Uncategorized"
                    desc = str(row.get("description", "")).strip()
                except Exception:
                    continue
                cat, _ = Category.objects.get_or_create(user=request.user, name=cat_name)
                Expense.objects.create(user=request.user, category=cat, amount=amt, description=desc, date=d)
                created += 1
            messages.success(request, f"Imported {created} expenses.")
            return redirect("finance:expense_list")
    else:
        form = CSVUploadForm()
    return render(request, "finance/import.html", {"form": form})


def parse_date_flexible(s: str | None) -> date:
    if not s:
        raise ValueError("Missing date")
    try:
        # Try ISO first for speed
        return date.fromisoformat(s.strip())
    except Exception:
        return dateparser.parse(s).date()


@login_required
def export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="expenses.csv"'
    writer = csv.writer(response)
    writer.writerow(["date", "amount", "category", "description"])
    for e in Expense.objects.filter(user=request.user).select_related("category").order_by("date"):
        writer.writerow([e.date.isoformat(), f"{e.amount}", e.category.name, e.description])
    return response


@login_required
def category_manage(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data["name"].strip()
            if name:
                Category.objects.get_or_create(user=request.user, name=name)
                messages.success(request, f"Category '{name}' created.")
                return redirect("finance:category_manage")
    else:
        form = CategoryForm()
    
    categories = Category.objects.filter(user=request.user).order_by("name")
    return render(request, "finance/categories.html", {"form": form, "categories": categories})


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("login")
