from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import random

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from finance.models import Category, Expense, Budget


class Command(BaseCommand):
    help = "Seed example users, categories, expenses, and budgets"

    def handle(self, *args, **options):
        User = get_user_model()
        user, _ = User.objects.get_or_create(username="demo", defaults={"email": "demo@example.com"})
        if not user.has_usable_password():
            user.set_password("demo1234")
            user.save()

        cats = [
            Category.objects.get_or_create(user=user, name=n)[0]
            for n in ["Groceries", "Rent", "Transport", "Dining", "Utilities", "Entertainment"]
        ]

        today = date.today()
        start = today - timedelta(days=180)

        # Expenses over last 6 months
        created = 0
        for i in range(300):
            d = start + timedelta(days=random.randint(0, 180))
            c = random.choice(cats)
            amt = Decimal(random.randint(5, 200)) + Decimal(random.randint(0, 99)) / Decimal(100)
            Expense.objects.create(user=user, category=c, amount=amt, description=f"Seed expense {i}", date=d)
            created += 1

        # Budgets for current month
        month_start = today.replace(day=1)
        next_month = (month_start + timedelta(days=32)).replace(day=1)
        for c in cats[:3]:
            Budget.objects.get_or_create(
                user=user,
                category=c,
                start_date=month_start,
                end_date=next_month - timedelta(days=1),
                defaults={"limit_amount": Decimal("500.00")},
            )

        self.stdout.write(self.style.SUCCESS(f"Seeded data for user 'demo' (password: demo1234). Created {created} expenses."))
