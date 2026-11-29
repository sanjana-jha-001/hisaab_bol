
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.transaction import Employer, Transaction
from app.schemas.transaction import (
    ExtractionResult,
    TransactionCreate,
    TransactionOut,
    EmployerSummary,
    WeeklySummary,
)
from app.services.extraction import extract_transaction, today_local


router = APIRouter(prefix="/api")


# Explicit aliases for employer names.
# Unknown names are kept separate; no fuzzy matching.
EMPLOYER_ALIASES = {
    "sharma ji": "sharma ji",
    "शर्मा जी": "sharma ji",
    "ramesh ji": "ramesh ji",
    "रमेश जी": "ramesh ji",
}


def normalize_employer_name(name: str) -> str:
    cleaned = " ".join(name.strip().split()).casefold()
    return EMPLOYER_ALIASES.get(cleaned, cleaned)


@router.post("/extract", response_model=ExtractionResult)
def extract(payload: dict):
    text = payload.get("text", "")

    if not isinstance(text, str) or not text.strip():
        raise HTTPException(
            400,
            "Please provide voice transcript or text."
        )

    return extract_transaction(text)


@router.post("/transactions", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db)
):
    # This endpoint is called only after user confirmation.
    if payload.kind == "work" and payload.subtype != "wage":
        raise HTTPException(
            422,
            "Work entries must use subtype 'wage'."
        )

    if payload.kind == "payment" and payload.subtype not in (
        "payment",
        "advance"
    ):
        raise HTTPException(
            422,
            "Payment entries must use subtype 'payment' or 'advance'."
        )

    normalized_name = normalize_employer_name(payload.employer)

    # Find an existing employer using normalized alias matching.
    employer = None

    for existing in db.query(Employer).order_by(Employer.id).all():
        if normalize_employer_name(existing.name) == normalized_name:
            employer = existing
            break

    if employer is None:
        employer = Employer(name=payload.employer.strip())
        db.add(employer)
        db.flush()

    tx = Transaction(
        employer_id=employer.id,
        transaction_date=payload.date,
        kind=payload.kind,
        subtype=payload.subtype,
        amount=payload.amount,
        hours_worked=payload.hours_worked,
        description=payload.description,
    )

    db.add(tx)
    db.commit()
    db.refresh(tx)

    return TransactionOut(
        id=tx.id,
        employer=employer.name,
        date=tx.transaction_date,
        kind=tx.kind,
        subtype=tx.subtype,
        amount=tx.amount,
        hours_worked=tx.hours_worked,
        description=tx.description,
    )


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    rows = (
        db.query(Transaction)
        .options(joinedload(Transaction.employer))
        .order_by(
            Transaction.transaction_date.desc(),
            Transaction.id.desc()
        )
        .limit(limit)
        .all()
    )

    return [
        TransactionOut(
            id=x.id,
            employer=x.employer.name,
            date=x.transaction_date,
            kind=x.kind,
            subtype=x.subtype,
            amount=x.amount,
            hours_worked=x.hours_worked,
            description=x.description,
        )
        for x in rows
    ]


@router.get("/employers", response_model=list[EmployerSummary])
def list_employers(db: Session = Depends(get_db)):
    employers = db.query(Employer).order_by(Employer.name).all()
    result = []

    for employer in employers:
        transactions = employer.transactions

        earned = sum(
            t.amount for t in transactions if t.kind == "work"
        )
        received = sum(
            t.amount for t in transactions if t.kind == "payment"
        )

        result.append(
            EmployerSummary(
                id=employer.id,
                name=employer.name,
                total_earned=earned,
                total_received=received,
                outstanding=earned - received,
                transaction_count=len(transactions),
            )
        )

    return result


@router.get("/summary/weekly", response_model=WeeklySummary)
def weekly_summary(
    end: date | None = None,
    db: Session = Depends(get_db)
):
    end = end or today_local()
    start = end - timedelta(days=6)

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end
        )
        .all()
    )

    earned = sum(
        t.amount for t in transactions if t.kind == "work"
    )
    received = sum(
        t.amount for t in transactions if t.kind == "payment"
    )
    work_days = len({
        t.transaction_date
        for t in transactions
        if t.kind == "work"
    })

    return WeeklySummary(
        start_date=start,
        end_date=end,
        total_earned=earned,
        total_received=received,
        outstanding_for_period=earned - received,
        work_days=work_days,
    )


@router.delete("/transactions/{transaction_id}", status_code=204)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    tx = db.get(Transaction, transaction_id)

    if tx is None:
        raise HTTPException(404, "Transaction not found")

    db.delete(tx)
    db.commit()
