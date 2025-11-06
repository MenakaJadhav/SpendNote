from __future__ import annotations

from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Optional

import jwt
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction

from .models import Expense, Budget, Category


api = FastAPI(title="Finance API", version="1.0.0")


security = HTTPBearer(auto_error=False)


def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(minutes=getattr(settings, "JWT_EXP_MINUTES", 60)),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=getattr(settings, "JWT_ALGORITHM", "HS256"))


def get_current_user(creds: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not creds or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = jwt.decode(
            creds.credentials,
            settings.SECRET_KEY,
            algorithms=[getattr(settings, "JWT_ALGORITHM", "HS256")],
        )
        sub = payload.get("sub")
        if not sub:
            raise ValueError("no sub")
        User = get_user_model()
        user = User.objects.get(pk=int(sub))
        return user
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@api.post("/token", response_model=TokenResponse)
def issue_token(payload: TokenRequest):
    user = authenticate(username=payload.username, password=payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(access_token=create_token(user.id))


class ExpenseIn(BaseModel):
    date: date
    amount: Decimal = Field(gt=0)
    category: str
    description: str | None = None


class ExpenseOut(BaseModel):
    id: int
    date: date
    amount: Decimal
    category: str
    description: str | None = None

    @classmethod
    def from_orm_obj(cls, e: Expense) -> "ExpenseOut":
        return cls(id=e.id, date=e.date, amount=e.amount, category=e.category.name, description=e.description)


@api.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(user=Depends(get_current_user)):
    qs = Expense.objects.filter(user=user).select_related("category").order_by("-date", "-id")[:500]
    return [ExpenseOut.from_orm_obj(e) for e in qs]


@api.post("/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(payload: ExpenseIn, user=Depends(get_current_user)):
    with transaction.atomic():
        cat, _ = Category.objects.get_or_create(user=user, name=payload.category.strip() or "Uncategorized")
        e = Expense.objects.create(
            user=user, category=cat, amount=payload.amount, description=payload.description or "", date=payload.date
        )
    return ExpenseOut.from_orm_obj(e)


@api.put("/expenses/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, payload: ExpenseIn, user=Depends(get_current_user)):
    e = Expense.objects.filter(id=expense_id, user=user).select_related("category").first()
    if not e:
        raise HTTPException(status_code=404, detail="Expense not found")
    with transaction.atomic():
        cat, _ = Category.objects.get_or_create(user=user, name=payload.category.strip() or "Uncategorized")
        e.category = cat
        e.amount = payload.amount
        e.description = payload.description or ""
        e.date = payload.date
        e.save()
    return ExpenseOut.from_orm_obj(e)


@api.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, user=Depends(get_current_user)):
    deleted, _ = Expense.objects.filter(id=expense_id, user=user).delete()
    if not deleted:
        raise HTTPException(status_code=404, detail="Expense not found")
    return None


class BudgetIn(BaseModel):
    category: str
    limit_amount: Decimal = Field(gt=0)
    start_date: date
    end_date: date


class BudgetOut(BaseModel):
    id: int
    category: str
    limit_amount: Decimal
    start_date: date
    end_date: date

    @classmethod
    def from_orm_obj(cls, b: Budget) -> "BudgetOut":
        return cls(
            id=b.id,
            category=b.category.name,
            limit_amount=b.limit_amount,
            start_date=b.start_date,
            end_date=b.end_date,
        )


@api.get("/budgets", response_model=list[BudgetOut])
def list_budgets(user=Depends(get_current_user)):
    qs = Budget.objects.filter(user=user).select_related("category").order_by("-start_date")[:200]
    return [BudgetOut.from_orm_obj(b) for b in qs]


@api.post("/budgets", response_model=BudgetOut, status_code=201)
def create_budget(payload: BudgetIn, user=Depends(get_current_user)):
    with transaction.atomic():
        cat, _ = Category.objects.get_or_create(user=user, name=payload.category.strip() or "Uncategorized")
        b = Budget.objects.create(
            user=user,
            category=cat,
            limit_amount=payload.limit_amount,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
    return BudgetOut.from_orm_obj(b)
