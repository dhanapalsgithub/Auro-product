import os
import datetime
import json
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from sqlalchemy.orm import joinedload
from sqlalchemy import create_engine, ForeignKey, text, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship, Mapped, mapped_column

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL") or "postgresql://neondb_owner:npg_T2MhSB8cwrNl@ep-falling-shadow-b395z9yn-pooler.c-4.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- DATABASE MODELS ---

class ShopModel(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    shop_no: Mapped[str] = mapped_column(unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    district: Mapped[Optional[str]] = mapped_column(nullable=True)
    location: Mapped[Optional[str]] = mapped_column(nullable=True)
    supervisor: Mapped[Optional[str]] = mapped_column(nullable=True)
    contact: Mapped[Optional[str]] = mapped_column(nullable=True)
    gst_number: Mapped[Optional[str]] = mapped_column(nullable=True)
    cycle_days: Mapped[Optional[int]] = mapped_column(default=5)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(default=datetime.datetime.utcnow)


class EntryModel(Base):
    __tablename__ = "entries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    shop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("shops.id"), nullable=True)
    box_type: Mapped[Optional[str]] = mapped_column(nullable=True)
    brandy_qty: Mapped[Optional[int]] = mapped_column(default=0)
    brandy_rate: Mapped[Optional[float]] = mapped_column(default=16.0)
    beer_qty: Mapped[Optional[int]] = mapped_column(default=0)
    beer_rate: Mapped[Optional[float]] = mapped_column(default=16.0)
    quantity: Mapped[int] = mapped_column(nullable=False, default=0)
    waste_kg: Mapped[float] = mapped_column(nullable=False, default=0.0)
    opening_balance_deducted: Mapped[Optional[float]] = mapped_column(default=0.0)
    taxable_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    cgst_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    sgst_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    total_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    entry_date: Mapped[datetime.datetime] = mapped_column(nullable=False, default=datetime.datetime.utcnow)
    notes: Mapped[Optional[str]] = mapped_column(nullable=True)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(default=datetime.datetime.utcnow)

    shop: Mapped[Optional["ShopModel"]] = relationship()
    payments: Mapped[List["PaymentModel"]] = relationship(back_populates="entry", cascade="all, delete-orphan")


class SettingModel(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(primary_key=True, index=True)
    value: Mapped[Optional[str]] = mapped_column(nullable=True)


class InvoiceModel(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    invoice_no: Mapped[str] = mapped_column(unique=True, index=True, nullable=False)
    shop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("shops.id"), nullable=True)
    customer_name: Mapped[Optional[str]] = mapped_column(nullable=True)
    party_name: Mapped[Optional[str]] = mapped_column(nullable=True)
    mobile: Mapped[Optional[str]] = mapped_column(nullable=True)
    address: Mapped[Optional[str]] = mapped_column(nullable=True)
    supervisor: Mapped[Optional[str]] = mapped_column(nullable=True)
    gst_number: Mapped[Optional[str]] = mapped_column(nullable=True)
    invoice_date: Mapped[datetime.datetime] = mapped_column(nullable=False, default=datetime.datetime.utcnow)
    invoice_type: Mapped[Optional[str]] = mapped_column(default="SALES")
    waste_kg: Mapped[Optional[float]] = mapped_column(default=0.0)
    taxable_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    total_amount: Mapped[Optional[float]] = mapped_column(default=0.0)
    amount_paid: Mapped[Optional[float]] = mapped_column(default=0.0)
    status: Mapped[Optional[str]] = mapped_column(default="unpaid")

    shop: Mapped[Optional["ShopModel"]] = relationship()
    items: Mapped[List["InvoiceItemModel"]] = relationship(back_populates="invoice", cascade="all, delete-orphan")
    payments: Mapped[List["PaymentModel"]] = relationship(back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItemModel(Base):
    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), nullable=False)
    description: Mapped[str] = mapped_column(nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False, default=1)
    rate: Mapped[float] = mapped_column(nullable=False, default=16.0)
    amount: Mapped[float] = mapped_column(nullable=False, default=0.0)

    invoice: Mapped["InvoiceModel"] = relationship(back_populates="items")


class PaymentModel(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    shop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("shops.id"), nullable=True)
    invoice_id: Mapped[Optional[int]] = mapped_column(ForeignKey("invoices.id"), nullable=True)
    entry_id: Mapped[Optional[int]] = mapped_column(ForeignKey("entries.id"), nullable=True)
    invoice_type: Mapped[Optional[str]] = mapped_column(default="SALE_INVOICE")
    amount: Mapped[float] = mapped_column(nullable=False, default=0.0)
    mode: Mapped[Optional[str]] = mapped_column(default="UPI")
    payment_date: Mapped[datetime.datetime] = mapped_column(default=datetime.datetime.utcnow)
    notes: Mapped[Optional[str]] = mapped_column(nullable=True)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(default=datetime.datetime.utcnow)

    invoice: Mapped[Optional["InvoiceModel"]] = relationship(back_populates="payments")
    entry: Mapped[Optional["EntryModel"]] = relationship(back_populates="payments")


class ExpenseModel(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    category: Mapped[str] = mapped_column(nullable=False, default="Auto Rent")
    amount: Mapped[float] = mapped_column(nullable=False, default=0.0)
    expense_date: Mapped[datetime.datetime] = mapped_column(nullable=False, default=datetime.datetime.utcnow)
    notes: Mapped[Optional[str]] = mapped_column(nullable=True)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(default=datetime.datetime.utcnow)


Base.metadata.create_all(bind=engine)

def migrate_db():
    with engine.connect() as conn:
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS waste_kg DOUBLE PRECISION DEFAULT 0.0;"))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS taxable_amount DOUBLE PRECISION DEFAULT 0.0;"))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS mobile VARCHAR;"))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS address VARCHAR;"))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS supervisor VARCHAR;"))
        conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS gst_number VARCHAR;"))
        conn.execute(text("ALTER TABLE shops ADD COLUMN IF NOT EXISTS gst_number VARCHAR;"))
        conn.commit()

migrate_db()

app = FastAPI(title="Auro Product API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- HELPER TO COMPUTE PURE OPENING BALANCE WITHOUT BULK PAYMENTS ---
def _compute_clean_opening_balance(db: Session):
    setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance").first()
    history_setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance_history").first()

    raw_ob = float(setting.value) if setting and setting.value else 0.0
    history = []
    if history_setting and history_setting.value:
        try:
            history = json.loads(history_setting.value)
        except Exception:
            history = []

    if not history:
        return raw_ob, []

    # Filter out any legacy auto-added payment/penalty entries so only genuine manual opening balance entries remain
    clean_history = [
        h for h in history
        if str(h.get("mode", "")).lower() not in ["add_from_payment", "penalty_deduction"]
        and "bulk payment" not in str(h.get("entered_by", "")).lower()
    ]

    # Reconstruct pure opening balance chronologically from clean manual entries
    ordered = list(reversed(clean_history))
    pure_ob = 0.0
    for h in ordered:
        amt = float(h.get("amount", 0.0))
        mode = str(h.get("mode", "replace")).lower()
        if mode == "add":
            pure_ob += amt
        else:
            pure_ob = amt

    # Sync cleaned values back if legacy payment additions were present
    if len(clean_history) != len(history):
        if setting:
            setting.value = str(pure_ob)
        if history_setting:
            history_setting.value = json.dumps(clean_history)
        db.commit()

    return pure_ob, clean_history


# --- PYDANTIC SCHEMAS ---
class OpeningBalanceUpdate(BaseModel):
    opening_balance: float
    mode: Optional[str] = "replace"
    entry_date: Optional[str] = None
    entered_by: Optional[str] = "Admin"

class ShopCreate(BaseModel):
    shop_no: str
    name: str
    district: Optional[str] = None
    location: Optional[str] = None
    supervisor: Optional[str] = None
    contact: Optional[str] = None
    gst_number: Optional[str] = None
    cycle_days: Optional[int] = 5


class EntryCreate(BaseModel):
    shop_id: Optional[int] = None
    box_type: Optional[str] = "Cotton Box"
    brandy_qty: Optional[int] = 0
    brandy_rate: Optional[float] = 16.0
    beer_qty: Optional[int] = 0
    beer_rate: Optional[float] = 16.0
    quantity: Optional[int] = 0
    waste_kg: Optional[float] = 0.0
    taxable_amount: Optional[float] = 0.0
    cgst_amount: Optional[float] = 0.0
    sgst_amount: Optional[float] = 0.0
    total_amount: Optional[float] = 0.0
    entry_date: Optional[str] = None
    notes: Optional[str] = None


class ItemCreate(BaseModel):
    description: str
    quantity: int = 1
    rate: float = 0.0
    amount: Optional[float] = 0.0


class InvoiceCreate(BaseModel):
    invoice_no: Optional[str] = None
    shop_id: Optional[int] = None
    party_name: Optional[str] = None
    customer_name: Optional[str] = None
    location: Optional[str] = None
    supervisor: Optional[str] = None
    contact: Optional[str] = None
    mobile: Optional[str] = None
    address: Optional[str] = None
    gst_number: Optional[str] = None
    invoice_date: Optional[str] = None
    invoice_type: Optional[str] = "SALES"
    truck_no: Optional[str] = None
    total_weight: Optional[float] = 0.0
    waste_kg: Optional[float] = 0.0
    taxable_amount: Optional[float] = 0.0
    total_amount: Optional[float] = 0.0
    amount_paid: Optional[float] = 0.0
    items: List[ItemCreate] = []


class PaymentCreate(BaseModel):
    shop_id: Optional[int] = None
    invoice_id: Optional[int] = None
    entry_id: Optional[int] = None
    invoice_type: Optional[str] = "SALE_INVOICE"
    amount: float = 0.0
    mode: Optional[str] = "UPI"
    payment_date: Optional[str] = None
    notes: Optional[str] = None


class BulkPaymentItem(BaseModel):
    shop_id: Optional[int] = None
    invoice_id: Optional[int] = None
    entry_id: Optional[int] = None
    invoice_no: Optional[str] = None
    shop_name: Optional[str] = None
    invoice_type: Optional[str] = "SALE_INVOICE"
    applied_amount: float = 0.0
    new_pending: float = 0.0
    closed: bool = False


class BulkPaymentBatchCreate(BaseModel):
    bulk_amount: float = 0.0
    penalty_amount: float = 0.0
    mode: Optional[str] = "UPI"
    payment_date: Optional[str] = None
    notes: Optional[str] = None
    tab_type: Optional[str] = "purchase"
    items: List[BulkPaymentItem] = []


class BulkPaymentBatchUpdate(BaseModel):
    bulk_amount: Optional[float] = None
    penalty_amount: Optional[float] = None
    mode: Optional[str] = None
    payment_date: Optional[str] = None
    notes: Optional[str] = None


class ExpenseCreate(BaseModel):
    category: Optional[str] = "Auto Rent"
    amount: float = 0.0
    expense_date: Optional[str] = None
    notes: Optional[str] = None


# --- SETTINGS / OPENING BALANCE ENDPOINTS ---

@app.post("/api/settings/opening-balance")
@app.post("/settings/opening-balance")
def update_opening_balance(payload: OpeningBalanceUpdate, db: Session = Depends(get_db)):
    current_val, history = _compute_clean_opening_balance(db)
    setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance").first()
    history_setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance_history").first()

    input_val = float(payload.opening_balance)

    if payload.mode and payload.mode.lower() == "add":
        new_total = current_val + input_val
    else:
        new_total = input_val

    if not setting:
        setting = SettingModel(key="opening_balance", value=str(new_total))
        db.add(setting)
    else:
        setting.value = str(new_total)

    new_log = {
        "id": int(datetime.datetime.utcnow().timestamp() * 1000),
        "amount": input_val,
        "mode": payload.mode or "replace",
        "total_after": new_total,
        "entry_date": payload.entry_date or datetime.datetime.utcnow().isoformat(),
        "entered_by": payload.entered_by or "Admin"
    }
    history.insert(0, new_log)

    if not history_setting:
        history_setting = SettingModel(key="opening_balance_history", value=json.dumps(history))
        db.add(history_setting)
    else:
        history_setting.value = json.dumps(history)

    db.commit()
    return {
        "message": "Opening balance updated successfully",
        "opening_balance": new_total,
        "history": history
    }

@app.get("/api/settings/opening-balance")
@app.get("/settings/opening-balance")
def get_opening_balance(db: Session = Depends(get_db)):
    pure_ob, history = _compute_clean_opening_balance(db)
    return {
        "opening_balance": pure_ob,
        "history": history
    }


# --- API ENDPOINTS ---

@app.get("/api/dashboard")
@app.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    total_shops = db.query(func.count(ShopModel.id)).scalar() or 0
    total_boxes = db.query(func.coalesce(func.sum(EntryModel.quantity), 0)).scalar() or 0
    total_waste = db.query(func.coalesce(func.sum(EntryModel.waste_kg), 0.0)).scalar() or 0.0
    total_revenue = db.query(func.coalesce(func.sum(InvoiceModel.total_amount), 0.0)).filter(InvoiceModel.invoice_type == "SALES").scalar() or 0.0

    shops = db.query(ShopModel).all()
    today = datetime.datetime.utcnow().date()
    reminders = []

    for shop in shops:
        latest_entry = db.query(EntryModel).filter(EntryModel.shop_id == shop.id).order_by(EntryModel.entry_date.desc()).first()
        cycle = shop.cycle_days or 5
        if latest_entry and latest_entry.entry_date:
            last_date = latest_entry.entry_date.date()
            next_pickup_date = last_date + datetime.timedelta(days=cycle)
            days_diff = (next_pickup_date - today).days
            if days_diff < 0:
                status = "overdue"
            elif days_diff == 0:
                status = "due_today"
            else:
                status = "upcoming"
            next_pickup_str = next_pickup_date.isoformat()
        else:
            status = "no_entry"
            next_pickup_str = today.isoformat()

        reminders.append({
            "shop_id": shop.id,
            "shop_no": shop.shop_no,
            "shop_name": shop.name,
            "status": status,
            "next_pickup": next_pickup_str
        })

    return {
        "shops_count": int(total_shops),
        "total_boxes": int(total_boxes),
        "total_waste_kg": float(total_waste),
        "total_invoiced": float(total_revenue),
        "reminders": reminders
    }


# --- SHOPS ENDPOINTS ---
@app.get("/api/shops")
@app.get("/shops")
def get_shops(search: Optional[str] = None, district: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(ShopModel)
    if search:
        query = query.filter((ShopModel.name.ilike(f"%{search}%")) | (ShopModel.shop_no.ilike(f"%{search}%")) | (ShopModel.gst_number.ilike(f"%{search}%")))
    if district:
        query = query.filter(ShopModel.district.ilike(f"%{district}%"))
    shops = query.all()
    return [{
        "id": s.id,
        "shop_no": s.shop_no,
        "name": s.name,
        "district": s.district,
        "location": s.location,
        "supervisor": s.supervisor,
        "contact": s.contact,
        "gst_number": s.gst_number,
        "cycle_days": s.cycle_days
    } for s in shops]

@app.get("/api/shops/districts")
@app.get("/shops/districts")
def get_shop_districts(db: Session = Depends(get_db)):
    districts = db.query(ShopModel.district).filter(ShopModel.district != None).distinct().all()
    return [d[0] for d in districts if d[0]]


@app.get("/api/settings/opening-balance-breakdown")
@app.get("/settings/opening-balance-breakdown")
def get_opening_balance_deduction_breakdown(db: Session = Depends(get_db)):
    base_opening, _ = _compute_clean_opening_balance(db)

    entries = db.query(EntryModel).options(joinedload(EntryModel.shop)).order_by(EntryModel.entry_date.asc(), EntryModel.id.asc()).all()

    running_opening_pool = base_opening
    breakdown = []
    total_deducted = 0.0

    for e in entries:
        shop_no = e.shop.shop_no if e.shop else f"Shop #{e.shop_id}"
        shop_name = e.shop.name if e.shop else "—"
        tot_amt = float(e.total_amount or 0.0)

        if running_opening_pool > 0 and tot_amt > 0:
            deducted = min(running_opening_pool, tot_amt)
            running_opening_pool -= deducted
            total_deducted += deducted
        else:
            deducted = 0.0

        net_payable = max(0.0, tot_amt - deducted)

        breakdown.append({
            "entry_id": e.id,
            "entry_date": e.entry_date.isoformat() if e.entry_date else "",
            "shop_no": shop_no,
            "shop_name": shop_name,
            "original_amount": tot_amt,
            "opening_deducted": deducted,
            "net_payable": net_payable,
            "remaining_opening_pool": running_opening_pool
        })

    # Sales Invoices (With GST) total - kept separate for the new summary card
    sales_invoices = db.query(InvoiceModel).filter(
        InvoiceModel.invoice_type.is_(None) | (~InvoiceModel.invoice_type.in_(["PURCHASE", "PURCHASE_ENTRY"]))
    ).all()
    total_sales_with_gst = sum([float(inv.total_amount or 0.0) for inv in sales_invoices])

    # Remaining Opening Balance stays untouched; separate summary adds Sales Invoice (With GST)
    after_sales_invoice_opening_balance = running_opening_pool + total_sales_with_gst

    return {
        "initial_opening_balance": base_opening,
        "total_deducted": total_deducted,
        "remaining_opening_balance": running_opening_pool,
        "total_sales_with_gst": total_sales_with_gst,
        "after_sales_invoice_opening_balance": after_sales_invoice_opening_balance,
        "breakdown": breakdown
    }

@app.post("/api/shops")
@app.post("/shops")
def create_shop(payload: ShopCreate, db: Session = Depends(get_db)):
    existing = db.query(ShopModel).filter(ShopModel.shop_no == payload.shop_no).first()
    if existing:
        raise HTTPException(status_code=400, detail="Shop number already exists")
    new_shop = ShopModel(
        shop_no=payload.shop_no,
        name=payload.name,
        district=payload.district,
        location=payload.location,
        supervisor=payload.supervisor,
        contact=payload.contact,
        gst_number=payload.gst_number,
        cycle_days=payload.cycle_days or 5
    )
    db.add(new_shop)
    db.commit()
    db.refresh(new_shop)
    return {"message": "Shop created successfully", "id": new_shop.id}

@app.delete("/api/settings/opening-balance-history/{log_id}")
@app.delete("/settings/opening-balance-history/{log_id}")
def delete_opening_balance_history(log_id: int, db: Session = Depends(get_db)):
    _, history = _compute_clean_opening_balance(db)
    history_setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance_history").first()
    setting = db.query(SettingModel).filter(SettingModel.key == "opening_balance").first()

    history = [h for h in history if h.get("id") != log_id]
    ordered = list(reversed(history))
    recalculated_total = 0.0
    for h in ordered:
        amt = float(h.get("amount", 0.0))
        if str(h.get("mode", "replace")).lower() == "add":
            recalculated_total += amt
        else:
            recalculated_total = amt

    if not setting:
        setting = SettingModel(key="opening_balance", value=str(recalculated_total))
        db.add(setting)
    else:
        setting.value = str(recalculated_total)

    if not history_setting:
        history_setting = SettingModel(key="opening_balance_history", value=json.dumps(history))
        db.add(history_setting)
    else:
        history_setting.value = json.dumps(history)

    db.commit()
    return {
        "message": "Opening balance history deleted and recalculated successfully",
        "opening_balance": recalculated_total,
        "history": history
    }


@app.put("/api/shops/{shop_id}")
@app.put("/shops/{shop_id}")
def update_shop(shop_id: int, payload: ShopCreate, db: Session = Depends(get_db)):
    shop = db.query(ShopModel).filter(ShopModel.id == shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    shop.shop_no = payload.shop_no
    shop.name = payload.name
    shop.district = payload.district
    shop.location = payload.location
    shop.supervisor = payload.supervisor
    shop.contact = payload.contact
    shop.gst_number = payload.gst_number
    shop.cycle_days = payload.cycle_days or 5

    db.commit()
    db.refresh(shop)
    return {"message": "Shop updated successfully", "id": shop.id}


@app.delete("/api/shops/{shop_id}")
@app.delete("/shops/{shop_id}")
def delete_shop(shop_id: int, db: Session = Depends(get_db)):
    shop = db.query(ShopModel).filter(ShopModel.id == shop_id).first()
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    db.delete(shop)
    db.commit()
    return {"message": "Shop deleted successfully"}


# --- ENTRIES ENDPOINTS ---

@app.get("/api/entries")
@app.get("/entries")
def get_entries(date: Optional[str] = None, shop_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(EntryModel)
    if date:
        try:
            start_dt = datetime.datetime.fromisoformat(date)
            end_dt = start_dt + datetime.timedelta(days=1)
            query = query.filter(EntryModel.entry_date >= start_dt, EntryModel.entry_date < end_dt)
        except Exception:
            pass
    if shop_id:
        query = query.filter(EntryModel.shop_id == shop_id)

    entries = query.order_by(EntryModel.entry_date.desc()).all()
    result = []
    for e in entries:
        shop_no = e.shop.shop_no if e.shop else "—"
        shop_name = e.shop.name if e.shop else "—"
        total_amt = e.total_amount or 0.0

        result.append({
            "id": e.id,
            "shop_id": e.shop_id,
            "shop_no": shop_no,
            "shop_name": shop_name,
            "brandy_qty": e.brandy_qty or 0,
            "beer_qty": e.beer_qty or 0,
            "quantity": e.quantity or 0,
            "waste_kg": e.waste_kg or 0.0,
            "opening_balance_deducted": e.opening_balance_deducted or 0.0,
            "total_amount": total_amt,
            "entry_date": e.entry_date.isoformat() if e.entry_date else None
        })
    return result


@app.post("/api/entries")
@app.post("/entries")
def create_entry(payload: EntryCreate, db: Session = Depends(get_db)):
    if payload.entry_date:
        try:
            entry_dt = datetime.datetime.fromisoformat(payload.entry_date)
        except Exception:
            entry_dt = datetime.datetime.utcnow()
    else:
        entry_dt = datetime.datetime.utcnow()

    if payload.shop_id:
        start_dt = datetime.datetime(entry_dt.year, entry_dt.month, entry_dt.day)
        end_dt = start_dt + datetime.timedelta(days=1)
        existing = db.query(EntryModel).filter(
            EntryModel.shop_id == payload.shop_id,
            EntryModel.entry_date >= start_dt,
            EntryModel.entry_date < end_dt
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="An entry for this shop on this date already exists!")

    total_qty = (payload.brandy_qty or 0) + (payload.beer_qty or 0)
    if total_qty == 0 and payload.quantity:
        total_qty = payload.quantity

    waste = payload.waste_kg
    if waste is None or waste == 0.0:
        waste = (payload.brandy_qty or 0) * 0.420

    new_entry = EntryModel(
        shop_id=payload.shop_id,
        box_type=payload.box_type,
        brandy_qty=payload.brandy_qty or 0,
        brandy_rate=payload.brandy_rate or 16.0,
        beer_qty=payload.beer_qty or 0,
        beer_rate=payload.beer_rate or 16.0,
        quantity=total_qty,
        waste_kg=float(waste),
        taxable_amount=payload.taxable_amount or 0.0,
        cgst_amount=payload.cgst_amount or 0.0,
        sgst_amount=payload.sgst_amount or 0.0,
        total_amount=payload.total_amount or 0.0,
        entry_date=entry_dt,
        notes=payload.notes
    )

    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)

    return {
        "message": "Entry created successfully",
        "id": new_entry.id,
        "shop_id": new_entry.shop_id,
        "quantity": new_entry.quantity,
        "total_amount": new_entry.total_amount
    }


@app.put("/api/entries/{entry_id}")
@app.put("/entries/{entry_id}")
def update_entry(entry_id: int, payload: EntryCreate, db: Session = Depends(get_db)):
    entry = db.query(EntryModel).filter(EntryModel.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")

    if payload.shop_id is not None:
        entry.shop_id = payload.shop_id
    if payload.box_type is not None:
        entry.box_type = payload.box_type
    if payload.brandy_qty is not None:
        entry.brandy_qty = payload.brandy_qty
    if payload.brandy_rate is not None:
        entry.brandy_rate = payload.brandy_rate
    if payload.beer_qty is not None:
        entry.beer_qty = payload.beer_qty
    if payload.beer_rate is not None:
        entry.beer_rate = payload.beer_rate

    total_qty = (entry.brandy_qty or 0) + (entry.beer_qty or 0)
    entry.quantity = total_qty

    waste = payload.waste_kg
    if waste is None or waste == 0.0:
        waste = (entry.brandy_qty or 0) * 0.420
    entry.waste_kg = float(waste)

    if payload.taxable_amount is not None:
        entry.taxable_amount = payload.taxable_amount
    if payload.cgst_amount is not None:
        entry.cgst_amount = payload.cgst_amount
    if payload.sgst_amount is not None:
        entry.sgst_amount = payload.sgst_amount
    if payload.total_amount is not None:
        entry.total_amount = payload.total_amount

    if payload.entry_date:
        try:
            entry.entry_date = datetime.datetime.fromisoformat(payload.entry_date)
        except Exception:
            pass
    if payload.notes is not None:
        entry.notes = payload.notes

    db.commit()
    db.refresh(entry)
    return {"message": "Entry updated successfully", "id": entry.id}


@app.delete("/api/entries/{entry_id}")
@app.delete("/entries/{entry_id}")
def delete_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = db.query(EntryModel).filter(EntryModel.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    db.delete(entry)
    db.commit()
    return {"message": "Entry deleted successfully"}


# --- INVOICE ENDPOINTS ---

@app.get("/api/invoices")
@app.get("/invoices")
def get_invoices(db: Session = Depends(get_db)):
    invoices = db.query(InvoiceModel).order_by(InvoiceModel.invoice_date.desc()).all()
    payments = db.query(PaymentModel).filter(PaymentModel.invoice_type != "PENALTY").all()
    payment_map = {}
    for p in payments:
        if p.invoice_id:
            payment_map[p.invoice_id] = payment_map.get(p.invoice_id, 0.0) + (p.amount or 0.0)

    result = []
    for i in invoices:
        paid = payment_map.get(i.id, i.amount_paid or 0.0)
        tot = i.total_amount or 0.0
        if paid >= tot and tot > 0:
            status = "paid"
        elif paid > 0:
            status = "partial"
        else:
            status = "unpaid"

        items = [{"id": item.id, "description": item.description, "quantity": item.quantity, "rate": item.rate, "amount": item.amount} for item in i.items]

        result.append({
            "id": i.id,
            "invoice_no": i.invoice_no,
            "shop_id": i.shop_id,
            "shop_no": i.shop.shop_no if i.shop else "—",
            "shop_name": i.shop.name if i.shop else (i.party_name or i.customer_name or "—"),
            "party_name": i.party_name or i.customer_name or "—",
            "customer_name": i.customer_name or i.party_name or "—",
            "location": i.address or (i.shop.location if i.shop else ""),
            "supervisor": i.supervisor,
            "contact": i.mobile,
            "gst_number": i.gst_number or (i.shop.gst_number if i.shop else ""),
            "waste_kg": i.waste_kg or 0.0,
            "taxable_amount": i.taxable_amount or 0.0,
            "total_amount": tot,
            "amount_paid": float(paid),
            "status": status,
            "invoice_date": i.invoice_date.isoformat() if i.invoice_date else None,
            "items": items
        })
    return result


@app.get("/api/invoices/{invoice_id}")
@app.get("/invoices/{invoice_id}")
def get_single_invoice(invoice_id: int, db: Session = Depends(get_db)):
    i = db.query(InvoiceModel).filter(InvoiceModel.id == invoice_id).first()
    if not i:
        raise HTTPException(status_code=404, detail="Invoice not found")

    items = [{"id": item.id, "description": item.description, "quantity": item.quantity, "rate": item.rate, "amount": item.amount} for item in i.items]
    return {
        "id": i.id,
        "invoice_no": i.invoice_no,
        "shop_id": i.shop_id,
        "shop_no": i.shop.shop_no if i.shop else "—",
        "party_name": i.party_name or i.customer_name or "—",
        "customer_name": i.customer_name or i.party_name or "—",
        "location": i.address or "",
        "supervisor": i.supervisor,
        "contact": i.mobile,
        "gst_number": i.gst_number or "",
        "waste_kg": i.waste_kg or 0.0,
        "taxable_amount": i.taxable_amount or 0.0,
        "total_amount": i.total_amount or 0.0,
        "amount_paid": i.amount_paid or 0.0,
        "status": i.status or "unpaid",
        "invoice_date": i.invoice_date.isoformat() if i.invoice_date else None,
        "items": items
    }


@app.post("/api/invoices")
@app.post("/invoices")
def create_invoice(payload: InvoiceCreate, db: Session = Depends(get_db)):
    try:
        if payload.invoice_date:
            try:
                inv_dt = datetime.datetime.fromisoformat(payload.invoice_date.replace("Z", "+00:00"))
            except Exception:
                inv_dt = datetime.datetime.utcnow()
        else:
            inv_dt = datetime.datetime.utcnow()

        inv_no = payload.invoice_no
        if inv_no:
            existing = db.query(InvoiceModel).filter(InvoiceModel.invoice_no == inv_no).first()
            if existing:
                raise HTTPException(status_code=400, detail=f"Invoice number '{inv_no}' already exists!")

        if not inv_no:
            last_inv = db.query(InvoiceModel).order_by(InvoiceModel.id.desc()).first()
            next_num = 1
            if last_inv and last_inv.invoice_no:
                try:
                    parts = last_inv.invoice_no.split("-")
                    if parts[-1].strip().isdigit():
                        next_num = int(parts[-1].strip()) + 1
                except Exception:
                    next_num = db.query(InvoiceModel).count() + 1
            inv_no = f"AP-INV-{next_num:05d}"

        new_inv = InvoiceModel(
            invoice_no=inv_no,
            shop_id=payload.shop_id,
            party_name=payload.party_name or payload.customer_name or "Party",
            customer_name=payload.customer_name or payload.party_name or "Party",
            mobile=payload.contact or payload.mobile,
            address=payload.location or payload.address,
            supervisor=payload.supervisor,
            gst_number=payload.gst_number,
            invoice_date=inv_dt,
            invoice_type=payload.invoice_type or "SALES",
            waste_kg=payload.waste_kg or 0.0,
            taxable_amount=payload.taxable_amount or 0.0,
            total_amount=payload.total_amount or 0.0,
            amount_paid=payload.amount_paid or 0.0,
            status="unpaid"
        )

        db.add(new_inv)
        db.commit()
        db.refresh(new_inv)

        if payload.items:
            for item in payload.items:
                new_item = InvoiceItemModel(
                    invoice_id=new_inv.id,
                    description=item.description,
                    quantity=item.quantity,
                    rate=item.rate,
                    amount=item.amount or (item.quantity * item.rate)
                )
                db.add(new_item)
            db.commit()

        return {"message": "Invoice created successfully", "id": new_inv.id, "invoice_no": new_inv.invoice_no}
    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))


@app.put("/api/invoices/{invoice_id}")
@app.put("/invoices/{invoice_id}")
def update_invoice(invoice_id: int, payload: InvoiceCreate, db: Session = Depends(get_db)):
    inv = db.query(InvoiceModel).filter(InvoiceModel.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if payload.invoice_no and payload.invoice_no != inv.invoice_no:
        existing = db.query(InvoiceModel).filter(InvoiceModel.invoice_no == payload.invoice_no).first()
        if existing:
            raise HTTPException(status_code=400, detail=f"Invoice number '{payload.invoice_no}' already exists!")
        inv.invoice_no = payload.invoice_no

    if payload.party_name:
        inv.party_name = payload.party_name
        inv.customer_name = payload.party_name
    if payload.location:
        inv.address = payload.location
    if payload.supervisor:
        inv.supervisor = payload.supervisor
    if payload.contact:
        inv.mobile = payload.contact
    if payload.gst_number is not None:
        inv.gst_number = payload.gst_number
    if payload.taxable_amount is not None:
        inv.taxable_amount = payload.taxable_amount
    if payload.total_amount is not None:
        inv.total_amount = payload.total_amount
    if payload.waste_kg is not None:
        inv.waste_kg = payload.waste_kg

    db.query(InvoiceItemModel).filter(InvoiceItemModel.invoice_id == invoice_id).delete()
    for item in payload.items:
        new_item = InvoiceItemModel(
            invoice_id=inv.id,
            description=item.description,
            quantity=item.quantity,
            rate=item.rate,
            amount=item.amount or (item.quantity * item.rate)
        )
        db.add(new_item)

    db.commit()
    return {"message": "Invoice updated successfully", "id": inv.id}


@app.delete("/api/invoices/{invoice_id}")
@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int, db: Session = Depends(get_db)):
    inv = db.query(InvoiceModel).filter(InvoiceModel.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    db.delete(inv)
    db.commit()
    return {"message": "Invoice deleted successfully"}


# --- PAYMENT & BULK PAYMENT ENDPOINTS ---

def _load_bulk_history(db: Session) -> list:
    setting = db.query(SettingModel).filter(SettingModel.key == "bulk_payment_history").first()
    if setting and setting.value:
        try:
            data = json.loads(setting.value)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def _save_bulk_history(db: Session, history: list):
    setting = db.query(SettingModel).filter(SettingModel.key == "bulk_payment_history").first()
    serialized = json.dumps(history)
    if not setting:
        db.add(SettingModel(key="bulk_payment_history", value=serialized))
    else:
        setting.value = serialized


@app.get("/api/bulk-payments")
@app.get("/bulk-payments")
def get_bulk_payments(db: Session = Depends(get_db)):
    history = _load_bulk_history(db)
    if history:
        return history

    # Backfill bulk payment receipts from legacy payment records if bulk_payment_history is empty
    payments = db.query(PaymentModel).filter(PaymentModel.invoice_type != "PENALTY").order_by(PaymentModel.payment_date.desc(), PaymentModel.id.asc()).all()
    grouped = {}
    for p in payments:
        notes_str = str(p.notes or "")
        if "bulk" in notes_str.lower() or p.entry_id is not None:
            dt_key = p.payment_date.date().isoformat() if p.payment_date else "unknown"
            tab = "PURCHASE" if (p.entry_id is not None or "PURCHASE" in str(p.invoice_type or "").upper()) else "SALES"
            key = f"{dt_key}_{tab}_{p.mode or 'UPI'}_{notes_str}"
            if key not in grouped:
                grouped[key] = {
                    "id": p.id,
                    "payment_date": p.payment_date.isoformat() if p.payment_date else datetime.datetime.utcnow().isoformat(),
                    "tab_type": tab,
                    "mode": p.mode or "UPI",
                    "notes": notes_str or "Bulk payment receipt",
                    "bulk_amount": 0.0,
                    "penalty_amount": 0.0,
                    "paid_count": 0,
                    "closed_count": 0,
                    "invoice_nos": [],
                    "closed_invoice_nos": [],
                    "items": []
                }
            inv_label = p.invoice.invoice_no if (p.invoice and p.invoice.invoice_no) else (f"#ENTRY-{p.entry_id}" if p.entry_id else f"#INV-{p.invoice_id}")
            grouped[key]["bulk_amount"] += float(p.amount or 0.0)
            grouped[key]["paid_count"] += 1
            grouped[key]["invoice_nos"].append(inv_label)
            if p.invoice and (p.invoice.status == "paid" or (p.invoice.amount_paid or 0.0) >= (p.invoice.total_amount or 0.0)):
                grouped[key]["closed_count"] += 1
                grouped[key]["closed_invoice_nos"].append(inv_label)

    return list(grouped.values())


@app.post("/api/bulk-payments")
@app.post("/bulk-payments")
def create_bulk_payment_batch(payload: BulkPaymentBatchCreate, db: Session = Depends(get_db)):
    pay_dt = datetime.datetime.utcnow()
    if payload.payment_date:
        try:
            pay_dt = datetime.datetime.fromisoformat(payload.payment_date.replace("Z", "+00:00"))
        except Exception:
            pass

    paid_invoice_nos = []
    closed_invoice_nos = []
    recorded_items = []

    for it in payload.items:
        if (it.applied_amount or 0.0) <= 0:
            continue

        new_payment = PaymentModel(
            shop_id=it.shop_id,
            invoice_id=it.invoice_id,
            entry_id=it.entry_id,
            invoice_type=it.invoice_type or ("PURCHASE_ENTRY" if (payload.tab_type or "").lower() == "purchase" else "SALE_INVOICE"),
            amount=float(it.applied_amount),
            mode=payload.mode or "UPI",
            payment_date=pay_dt,
            notes=payload.notes or "Bulk payment"
        )
        db.add(new_payment)

        inv_label = it.invoice_no or (f"#INV-{it.invoice_id}" if it.invoice_id else f"#ENTRY-{it.entry_id}")
        is_closed = bool(it.closed) or ((it.new_pending or 0.0) <= 0)

        if it.invoice_id:
            inv = db.query(InvoiceModel).filter(InvoiceModel.id == it.invoice_id).first()
            if inv:
                inv.amount_paid = (inv.amount_paid or 0.0) + float(it.applied_amount)
                inv_label = inv.invoice_no or inv_label
                if inv.amount_paid >= (inv.total_amount or 0.0):
                    inv.status = "paid"
                    is_closed = True
                elif inv.amount_paid > 0:
                    inv.status = "partial"

        paid_invoice_nos.append(inv_label)
        if is_closed:
            closed_invoice_nos.append(inv_label)

        recorded_items.append({
            "invoice_no": inv_label,
            "shop_name": it.shop_name or "—",
            "applied_amount": float(it.applied_amount),
            "new_pending": float(it.new_pending or 0.0),
            "closed": is_closed
        })

    # Penalty is recorded standalone (never locked into any specific invoice)
    penalty_val = float(payload.penalty_amount or 0.0)
    if penalty_val > 0:
        db.add(PaymentModel(
            shop_id=None,
            invoice_id=None,
            entry_id=None,
            invoice_type="PENALTY",
            amount=penalty_val,
            mode="Penalty",
            payment_date=pay_dt,
            notes=payload.notes or "Penalty"
        ))

    # Bulk payments are NEVER added to opening_balance; stored strictly in bulk_payment_history & payment receipts
    batch_record = {
        "id": int(datetime.datetime.utcnow().timestamp() * 1000),
        "payment_date": pay_dt.isoformat(),
        "tab_type": (payload.tab_type or "purchase").upper(),
        "mode": payload.mode or "UPI",
        "notes": payload.notes or "Bulk payment settlement",
        "bulk_amount": float(payload.bulk_amount or 0.0),
        "penalty_amount": penalty_val,
        "paid_count": len(paid_invoice_nos),
        "closed_count": len(closed_invoice_nos),
        "invoice_nos": paid_invoice_nos,
        "closed_invoice_nos": closed_invoice_nos,
        "items": recorded_items
    }

    history = _load_bulk_history(db)
    history.insert(0, batch_record)
    _save_bulk_history(db, history)

    db.commit()
    return {"message": "Bulk payment batch recorded", "batch": batch_record}

@app.put("/api/bulk-payments/{batch_id}")
@app.put("/bulk-payments/{batch_id}")
def update_bulk_payment_batch(batch_id: int, payload: BulkPaymentBatchUpdate, db: Session = Depends(get_db)):
    history = _load_bulk_history(db)
    target_idx = next((idx for idx, b in enumerate(history) if b.get("id") == batch_id), None)
    if target_idx is None:
        raise HTTPException(status_code=404, detail="Bulk payment batch not found")

    batch = history[target_idx]
    old_bulk_amount = float(batch.get("bulk_amount") or 0.0)
    new_bulk_amount = float(payload.bulk_amount) if payload.bulk_amount is not None else old_bulk_amount

    # 1. பழைய தொகைக்கும் புதிய தொகைக்கும் உள்ள வித்தியாசத்தை Invoice & Payment table-ல் அப்டேட் செய்தல்
    if payload.bulk_amount is not None and new_bulk_amount != old_bulk_amount:
        batch_notes = batch.get("notes")
        batch_mode = batch.get("mode")
        batch_dt_str = batch.get("payment_date")

        # இந்த Batch-க்கு உரிய PaymentModel ரெக்கார்டுகளைக் கண்டறிதல்
        matching_query = db.query(PaymentModel).filter(PaymentModel.invoice_type != "PENALTY")
        if batch_notes:
            matching_query = matching_query.filter(PaymentModel.notes == batch_notes)
        if batch_mode:
            matching_query = matching_query.filter(PaymentModel.mode == batch_mode)
        if batch_dt_str:
            try:
                dt_obj = datetime.datetime.fromisoformat(str(batch_dt_str).replace("Z", "+00:00"))
                day_start = datetime.datetime(dt_obj.year, dt_obj.month, dt_obj.day)
                day_end = day_start + datetime.timedelta(days=1)
                matching_query = matching_query.filter(
                    PaymentModel.payment_date >= day_start,
                    PaymentModel.payment_date < day_end
                )
            except Exception:
                pass

        matching_payments = matching_query.order_by(PaymentModel.id.asc()).all()

        if matching_payments:
            # புதிய Bulk Amount-ஐ இன்வாய்ஸ்களுக்கு ஏற்ப மீண்டும் பிரித்துக் கொடுத்தல்
            remaining = new_bulk_amount
            updated_items = []
            paid_nos = []
            closed_nos = []

            for p in matching_payments:
                inv = db.query(InvoiceModel).filter(InvoiceModel.id == p.invoice_id).first() if p.invoice_id else None
                old_p_amt = float(p.amount or 0.0)

                if inv:
                    # பழைய payment-ஐ முதலில் கழித்துவிட்டு புதிய amount-ஐக் கணக்கிடுதல்
                    base_paid = max(0.0, float(inv.amount_paid or 0.0) - old_p_amt)
                    tot_inv = float(inv.total_amount or 0.0)
                    max_payable = max(0.0, tot_inv - base_paid)
                    new_p_amt = min(remaining, max_payable)
                    remaining = max(0.0, remaining - new_p_amt)

                    p.amount = new_p_amt
                    if payload.mode is not None:
                        p.mode = payload.mode
                    if payload.notes is not None:
                        p.notes = payload.notes

                    inv.amount_paid = base_paid + new_p_amt
                    if inv.amount_paid >= tot_inv and tot_inv > 0:
                        inv.status = "paid"
                        is_closed = True
                    elif inv.amount_paid > 0:
                        inv.status = "partial"
                        is_closed = False
                    else:
                        inv.status = "unpaid"
                        is_closed = False

                    inv_label = inv.invoice_no or f"#INV-{inv.id}"
                    if new_p_amt > 0:
                        paid_nos.append(inv_label)
                        if is_closed:
                            closed_nos.append(inv_label)
                    updated_items.append({
                        "invoice_no": inv_label,
                        "shop_name": inv.party_name or inv.customer_name or "—",
                        "applied_amount": new_p_amt,
                        "new_pending": max(0.0, tot_inv - inv.amount_paid),
                        "closed": is_closed
                    })
                else:
                    new_p_amt = min(remaining, old_p_amt)
                    remaining = max(0.0, remaining - new_p_amt)
                    p.amount = new_p_amt

            batch["items"] = updated_items
            batch["invoice_nos"] = paid_nos
            batch["closed_invoice_nos"] = closed_nos
            batch["paid_count"] = len(paid_nos)
            batch["closed_count"] = len(closed_nos)

    if payload.bulk_amount is not None:
        batch["bulk_amount"] = new_bulk_amount
    if payload.penalty_amount is not None:
        batch["penalty_amount"] = float(payload.penalty_amount)
    if payload.mode is not None:
        batch["mode"] = payload.mode
    if payload.notes is not None:
        batch["notes"] = payload.notes
    if payload.payment_date is not None:
        try:
            parsed_dt = datetime.datetime.fromisoformat(payload.payment_date.replace("Z", "+00:00"))
            batch["payment_date"] = parsed_dt.isoformat()
        except Exception:
            batch["payment_date"] = payload.payment_date

    history[target_idx] = batch
    _save_bulk_history(db, history)
    db.commit()
    return {"message": "Bulk payment batch updated and invoice balances synced", "batch": batch}
@app.post("/api/payments/reconcile-sales")
@app.post("/payments/reconcile-sales")
def reconcile_sales_payments(db: Session = Depends(get_db)):
    invoices = db.query(InvoiceModel).all()
    adjusted_payments = 0

    for inv in invoices:
        inv_total = float(inv.total_amount or 0.0)
        valid_payments = db.query(PaymentModel).filter(
            PaymentModel.invoice_id == inv.id,
            PaymentModel.invoice_type != "PENALTY"
        ).order_by(PaymentModel.id.asc()).all()

        running_paid = 0.0
        for p in valid_payments:
            p_amt = float(p.amount or 0.0)
            if p_amt <= 0:
                continue

            if inv_total > 0 and (running_paid + p_amt) > inv_total:
                allowed = max(0.0, inv_total - running_paid)
                if allowed <= 0:
                    db.delete(p)
                    adjusted_payments += 1
                else:
                    p.amount = allowed
                    running_paid += allowed
                    adjusted_payments += 1
            else:
                running_paid += p_amt

        inv.amount_paid = running_paid
        if running_paid >= inv_total and inv_total > 0:
            inv.status = "paid"
        elif running_paid > 0:
            inv.status = "partial"
        else:
            inv.status = "unpaid"

    db.commit()
    return {
        "message": "Sales payments reconciled against invoice totals",
        "adjusted_or_removed_payments": adjusted_payments
    }
@app.post("/api/payments/fix-sales-diff")
@app.post("/payments/fix-sales-diff")
def fix_sales_diff(diff_amount: float = 10000.0, db: Session = Depends(get_db)):
    if diff_amount <= 0:
        raise HTTPException(status_code=400, detail="diff_amount must be greater than 0")

    rem_to_reduce = float(diff_amount)
    # சமீபத்திய Sales payment ரெக்கார்டுகளிலிருந்து அந்த வித்தியாசத்தைக் கழித்தல்
    recent_payments = db.query(PaymentModel).filter(
        PaymentModel.invoice_type != "PENALTY",
        PaymentModel.invoice_id.isnot(None)
    ).order_by(PaymentModel.id.desc()).all()

    for p in recent_payments:
        if rem_to_reduce <= 0:
            break
        p_amt = float(p.amount or 0.0)
        if p_amt <= 0:
            continue

        reduce_by = min(p_amt, rem_to_reduce)
        new_p_amt = p_amt - reduce_by
        rem_to_reduce -= reduce_by

        if new_p_amt <= 0:
            db.delete(p)
        else:
            p.amount = new_p_amt

        if p.invoice_id:
            inv = db.query(InvoiceModel).filter(InvoiceModel.id == p.invoice_id).first()
            if inv:
                inv.amount_paid = max(0.0, float(inv.amount_paid or 0.0) - reduce_by)
                tot = float(inv.total_amount or 0.0)
                if inv.amount_paid >= tot and tot > 0:
                    inv.status = "paid"
                elif inv.amount_paid > 0:
                    inv.status = "partial"
                else:
                    inv.status = "unpaid"

    db.commit()
    return {
        "message": "Adjusted sales payment amount",
        "reduced_amount": float(diff_amount) - rem_to_reduce,
        "unapplied_remainder": rem_to_reduce
    }


@app.delete("/api/bulk-payments/{batch_id}")
@app.delete("/bulk-payments/{batch_id}")
def delete_bulk_payment_batch(batch_id: int, db: Session = Depends(get_db)):
    history = _load_bulk_history(db)
    target_batch = next((b for b in history if b.get("id") == batch_id), None)
    updated = [b for b in history if b.get("id") != batch_id]

    if target_batch:
        batch_notes = target_batch.get("notes")
        batch_mode = target_batch.get("mode")
        batch_dt_str = target_batch.get("payment_date")
        batch_items = target_batch.get("items") or []

        matching_payments_query = db.query(PaymentModel).filter(PaymentModel.invoice_type != "PENALTY")
        if batch_notes:
            matching_payments_query = matching_payments_query.filter(PaymentModel.notes == batch_notes)
        if batch_mode:
            matching_payments_query = matching_payments_query.filter(PaymentModel.mode == batch_mode)
        if batch_dt_str:
            try:
                dt_obj = datetime.datetime.fromisoformat(str(batch_dt_str).replace("Z", "+00:00"))
                day_start = datetime.datetime(dt_obj.year, dt_obj.month, dt_obj.day)
                day_end = day_start + datetime.timedelta(days=1)
                matching_payments_query = matching_payments_query.filter(
                    PaymentModel.payment_date >= day_start,
                    PaymentModel.payment_date < day_end
                )
            except Exception:
                pass

        matching_payments = matching_payments_query.all()
        for p in matching_payments:
            if p.invoice_id:
                inv = db.query(InvoiceModel).filter(InvoiceModel.id == p.invoice_id).first()
                if inv:
                    inv.amount_paid = max(0.0, float(inv.amount_paid or 0.0) - float(p.amount or 0.0))
                    tot = float(inv.total_amount or 0.0)
                    if inv.amount_paid >= tot and tot > 0:
                        inv.status = "paid"
                    elif inv.amount_paid > 0:
                        inv.status = "partial"
                    else:
                        inv.status = "unpaid"
            db.delete(p)

        if not matching_payments and batch_items:
            for it in batch_items:
                inv_no = it.get("invoice_no")
                applied_amt = float(it.get("applied_amount") or 0.0)
                if inv_no and applied_amt > 0:
                    inv = db.query(InvoiceModel).filter(InvoiceModel.invoice_no == inv_no).first()
                    if inv:
                        inv.amount_paid = max(0.0, float(inv.amount_paid or 0.0) - applied_amt)
                        tot = float(inv.total_amount or 0.0)
                        if inv.amount_paid >= tot and tot > 0:
                            inv.status = "paid"
                        elif inv.amount_paid > 0:
                            inv.status = "partial"
                        else:
                            inv.status = "unpaid"

    _save_bulk_history(db, updated)
    db.commit()
    return {"message": "Bulk payment history entry removed"}


@app.get("/api/payments")
@app.get("/payments")
def get_payments(db: Session = Depends(get_db)):
    payments = db.query(PaymentModel).order_by(PaymentModel.payment_date.desc()).all()
    result = []
    for p in payments:
        inv_no = "—"
        if (p.mode == "Penalty") or ((p.invoice_type or "").upper() == "PENALTY"):
            inv_no = "Penalty"
        elif p.invoice and p.invoice.invoice_no:
            inv_no = p.invoice.invoice_no
        elif p.entry_id:
            inv_no = f"#ENTRY-{p.entry_id}"

        result.append({
            "id": p.id,
            "shop_id": p.shop_id,
            "invoice_id": p.invoice_id,
            "invoice_no": inv_no,
            "entry_id": p.entry_id,
            "invoice_type": p.invoice_type,
            "amount": p.amount,
            "mode": p.mode,
            "payment_date": p.payment_date.isoformat() if p.payment_date else None,
            "notes": p.notes
        })
    return result

@app.post("/api/payments")
@app.post("/payments")
def create_payment(payload: PaymentCreate, db: Session = Depends(get_db)):
    pay_dt = datetime.datetime.utcnow()
    if payload.payment_date:
        try:
            pay_dt = datetime.datetime.fromisoformat(payload.payment_date.replace("Z", "+00:00"))
        except Exception:
            pass

    is_penalty = (payload.mode == "Penalty") or ((payload.invoice_type or "").upper() == "PENALTY")

    new_payment = PaymentModel(
        shop_id=None if is_penalty else payload.shop_id,
        invoice_id=None if is_penalty else payload.invoice_id,
        entry_id=None if is_penalty else payload.entry_id,
        invoice_type="PENALTY" if is_penalty else (payload.invoice_type or "SALE_INVOICE"),
        amount=float(payload.amount),
        mode="Penalty" if is_penalty else (payload.mode or "UPI"),
        payment_date=pay_dt,
        notes=payload.notes or ("Penalty" if is_penalty else None)
    )
    db.add(new_payment)

    if not is_penalty and payload.invoice_id:
        inv = db.query(InvoiceModel).filter(InvoiceModel.id == payload.invoice_id).first()
        if inv:
            inv.amount_paid = (inv.amount_paid or 0.0) + float(payload.amount)
            if inv.amount_paid >= (inv.total_amount or 0.0):
                inv.status = "paid"
            elif inv.amount_paid > 0:
                inv.status = "partial"

    db.commit()
    db.refresh(new_payment)
    return {
        "message": "Penalty recorded successfully" if is_penalty else "Payment recorded successfully",
        "id": new_payment.id
    }

@app.delete("/api/payments/{payment_id}")
@app.delete("/payments/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    payment = db.query(PaymentModel).filter(PaymentModel.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    is_penalty = (payment.mode == "Penalty") or ((payment.invoice_type or "").upper() == "PENALTY")
    if not is_penalty and payment.invoice_id:
        inv = db.query(InvoiceModel).filter(InvoiceModel.id == payment.invoice_id).first()
        if inv:
            inv.amount_paid = max(0.0, (inv.amount_paid or 0.0) - (payment.amount or 0.0))
            tot = inv.total_amount or 0.0
            if inv.amount_paid >= tot and tot > 0:
                inv.status = "paid"
            elif inv.amount_paid > 0:
                inv.status = "partial"
            else:
                inv.status = "unpaid"

    db.delete(payment)
    db.commit()
    return {"message": "Payment deleted successfully"}


# --- COLLECTIONS / LEDGER ENDPOINT ---

@app.get("/api/collections")
@app.get("/collections")
def get_collections(db: Session = Depends(get_db)):
    shops = db.query(ShopModel).all()
    invoices = db.query(InvoiceModel).all()
    entries = db.query(EntryModel).all()
    payments = db.query(PaymentModel).filter(PaymentModel.invoice_type != "PENALTY").all()
    expenses = db.query(ExpenseModel).all()

    global_opening_balance, _ = _compute_clean_opening_balance(db)

    invoice_paid_map = {}
    for p in payments:
        if p.invoice_id:
            invoice_paid_map[p.invoice_id] = invoice_paid_map.get(p.invoice_id, 0.0) + (p.amount or 0.0)

    shop_data = {}
    for s in shops:
        shop_data[s.id] = {
            "shop_id": s.id,
            "shop_no": s.shop_no,
            "name": s.name,
            "location": s.location or s.district or "—",
            "purchase_amount": 0.0,
            "invoiced": 0.0,
            "paid": 0.0,
            "outstanding": 0.0,
            "date": s.created_at.isoformat() if s.created_at else datetime.datetime.utcnow().isoformat()
        }

    for e in entries:
        sid = e.shop_id
        if sid and sid in shop_data:
            shop_data[sid]["purchase_amount"] += (e.total_amount or 0.0)
            if e.entry_date:
                shop_data[sid]["date"] = e.entry_date.isoformat()

    total_revenue = 0.0
    for i in invoices:
        sid = i.shop_id
        inv_total = i.total_amount or 0.0
        if i.invoice_type and i.invoice_type.upper() == "SALES":
            total_revenue += inv_total

        if sid and sid in shop_data:
            inv_paid = invoice_paid_map.get(i.id, i.amount_paid or 0.0)
            shop_data[sid]["invoiced"] += inv_total
            shop_data[sid]["paid"] += inv_paid
            if i.invoice_date:
                shop_data[sid]["date"] = i.invoice_date.isoformat()

    total_expenses = sum([exp.amount or 0.0 for exp in expenses])

    rows = []
    for sid, data in shop_data.items():
        data["outstanding"] = max(0.0, data["purchase_amount"] + data["invoiced"] - data["paid"])
        rows.append(data)

    return {
        "rows": rows,
        "global_opening_balance": global_opening_balance,
        "total_revenue": total_revenue,
        "total_expenses": total_expenses
    }


# --- REPORTS ENDPOINTS & ALL-UNSOLD ENDPOINT ---
def calculate_stock_and_statuses(db: Session, start_dt=None, end_dt=None):
    try:
        all_historical_entries = db.query(EntryModel).options(joinedload(EntryModel.shop)).order_by(EntryModel.entry_date.asc(), EntryModel.id.asc()).all()
        all_entries_cumulative = all_historical_entries

        invoice_query = db.query(InvoiceModel).options(joinedload(InvoiceModel.items), joinedload(InvoiceModel.shop))
        if start_dt and end_dt:
            invoice_query = invoice_query.filter(InvoiceModel.invoice_date >= start_dt, InvoiceModel.invoice_date < end_dt)
        all_invoices_sorted = invoice_query.order_by(InvoiceModel.invoice_date.asc(), InvoiceModel.id.asc()).all()
        all_invoices_cumulative = invoice_query.all()

        total_entries_qty = sum([float(e.quantity or 0) for e in all_entries_cumulative])
        total_stock_qty = total_entries_qty

        raw_sold_beer = 0.0
        raw_sold_brandy = 0.0
        for inv in all_invoices_cumulative:
            if not inv.invoice_type or inv.invoice_type.upper() not in ["PURCHASE", "PURCHASE_ENTRY"]:
                if inv.items:
                    for item in inv.items:
                        desc = (item.description or "").lower()
                        qty = float(item.quantity or 0)
                        if "beer" in desc:
                            raw_sold_beer += qty
                        elif "brandy" in desc:
                            raw_sold_brandy += qty
                        else:
                            raw_sold_beer += qty / 2.0
                            raw_sold_brandy += qty / 2.0

        sold_stock_qty = raw_sold_beer + raw_sold_brandy
        balance_stock_qty = total_stock_qty - sold_stock_qty

        entry_allocations = {}
        for e in all_historical_entries:
            b_qty = float(e.beer_qty or 0)
            br_qty = float(e.brandy_qty or 0)
            if b_qty == 0 and br_qty == 0 and e.quantity:
                b_qty = float(e.quantity) / 2.0
                br_qty = float(e.quantity) / 2.0

            entry_allocations[e.id] = {
                "entry": e,
                "beer_total": b_qty,
                "beer_remaining": b_qty,
                "brandy_total": br_qty,
                "brandy_remaining": br_qty,
                "matched_invoices": set()
            }

        invoice_queue = []
        for inv in all_invoices_sorted:
            if not inv.invoice_type or inv.invoice_type.upper() not in ["PURCHASE", "PURCHASE_ENTRY"]:
                if inv.items:
                    for item in inv.items:
                        inv_qty = float(item.quantity or 0)
                        if inv_qty > 0 and inv.invoice_no:
                            invoice_queue.append({"invoice_no": inv.invoice_no, "qty": inv_qty})

        inv_ptr = 0
        inv_rem = invoice_queue[0]["qty"] if invoice_queue else 0.0

        for e_id, alloc in entry_allocations.items():
            if inv_ptr >= len(invoice_queue):
                break

            consumed_total = (alloc["beer_total"] - alloc["beer_remaining"]) + (alloc["brandy_total"] - alloc["brandy_remaining"])
            temp_take = (alloc["beer_total"] + alloc["brandy_total"]) - consumed_total

            while temp_take > 0 and inv_ptr < len(invoice_queue):
                cur_inv = invoice_queue[inv_ptr]
                consumed = min(temp_take, inv_rem)
                if consumed > 0:
                    alloc["matched_invoices"].add(cur_inv["invoice_no"])
                    alloc["beer_remaining"] = max(0.0, alloc["beer_remaining"] - (consumed / 2.0))
                    alloc["brandy_remaining"] = max(0.0, alloc["brandy_remaining"] - (consumed / 2.0))
                    temp_take -= consumed
                    inv_rem -= consumed
                if inv_rem <= 0:
                    inv_ptr += 1
                    if inv_ptr < len(invoice_queue):
                        inv_rem = invoice_queue[inv_ptr]["qty"]
                else:
                    break

        entry_status_map = {}
        entry_invoice_map = {}
        unsold_records = []

        for e_id, alloc in entry_allocations.items():
            e = alloc["entry"]
            orig_qty = float(e.quantity or (alloc["beer_total"] + alloc["brandy_total"]))
            rem_beer = alloc["beer_remaining"]
            rem_brandy = alloc["brandy_remaining"]
            rem_qty = rem_beer + rem_brandy

            matched_invs = list(alloc["matched_invoices"])
            inv_str = ", ".join(matched_invs) if matched_invs else "—"
            shop_name = e.shop.name if e.shop and e.shop.name else "—"
            date_str = e.entry_date.isoformat() if e.entry_date else ""

            if rem_qty >= orig_qty:
                entry_status_map[e.id] = "Unsold"
                entry_invoice_map[e.id] = "—"
                unsold_records.append({
                    "id": e.id,
                    "date": date_str,
                    "shop_name": shop_name,
                    "box_type": f"Beer: {int(rem_beer)} | Brandy: {int(rem_brandy)}",
                    "quantity": orig_qty,
                    "waste_kg": e.waste_kg or 0.0,
                    "total_amount": e.total_amount or 0.0,
                    "status": "Unsold",
                    "invoice_no": "—"
                })
            elif rem_qty <= 0:
                entry_status_map[e.id] = "Sold"
                entry_invoice_map[e.id] = inv_str
            else:
                entry_status_map[e.id] = "Partially Sold"
                entry_invoice_map[e.id] = inv_str
                unsold_records.append({
                    "id": e.id,
                    "date": date_str,
                    "shop_name": shop_name,
                    "box_type": f"Beer: {int(rem_beer)} | Brandy: {int(rem_brandy)}",
                    "quantity": rem_qty,
                    "waste_kg": e.waste_kg or 0.0,
                    "total_amount": (e.total_amount or 0.0) * (rem_qty / orig_qty) if orig_qty > 0 else 0.0,
                    "status": "Unsold",
                    "invoice_no": "—"
                })

        return {
            "total_stock": total_stock_qty,
            "sold_stock": sold_stock_qty,
            "balance_stock": balance_stock_qty,
            "entry_status_map": entry_status_map,
            "entry_invoice_map": entry_invoice_map,
            "unsold_records": unsold_records
        }
    except Exception as ex:
        import traceback
        traceback.print_exc()
        return {
            "total_stock": 0.0,
            "sold_stock": 0.0,
            "balance_stock": 0.0,
            "entry_status_map": {},
            "entry_invoice_map": {},
            "unsold_records": []
        }

@app.get("/api/reports/daily")
@app.get("/reports/daily")
def get_daily_report(day: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None, all_time: Optional[bool] = False, db: Session = Depends(get_db)):
    if start_date and end_date:
        try:
            start_dt = datetime.datetime.fromisoformat(start_date)
            end_dt = datetime.datetime.fromisoformat(end_date) + datetime.timedelta(days=1)
        except Exception:
            target_date = datetime.datetime.utcnow().date()
            start_dt = datetime.datetime(target_date.year, target_date.month, target_date.day)
            end_dt = start_dt + datetime.timedelta(days=1)
    else:
        target_date = datetime.datetime.utcnow().date()
        if day:
            try:
                target_date = datetime.date.fromisoformat(day)
            except Exception:
                pass
        start_dt = datetime.datetime(target_date.year, target_date.month, target_date.day)
        end_dt = start_dt + datetime.timedelta(days=1)

    invoices = db.query(InvoiceModel).options(joinedload(InvoiceModel.items)).filter(
        InvoiceModel.invoice_date >= start_dt,
        InvoiceModel.invoice_date < end_dt
    ).all()
    entries = db.query(EntryModel).options(joinedload(EntryModel.shop)).filter(
        EntryModel.entry_date >= start_dt,
        EntryModel.entry_date < end_dt
    ).all()

    stock_data = calculate_stock_and_statuses(db)
    entry_status_map = stock_data["entry_status_map"]
    entry_invoice_map = stock_data["entry_invoice_map"]

    purchase_invoice_total = 0.0
    sale_invoice_total = 0.0
    gst_collected_sales = 0.0
    gst_collected_purchase = 0.0

    for e in entries:
        tot = e.total_amount or 0.0
        taxable = e.taxable_amount or 0.0
        gst = (e.cgst_amount or 0.0) + (e.sgst_amount or 0.0)
        if gst == 0.0 and tot > taxable:
            gst = tot - taxable
        purchase_invoice_total += tot
        gst_collected_purchase += gst

    invoice_records = []
    for inv in invoices:
        tot = inv.total_amount or 0.0
        taxable = inv.taxable_amount or 0.0
        gst = tot - taxable

        if inv.invoice_type and inv.invoice_type.upper() in ["PURCHASE", "PURCHASE_ENTRY"]:
            purchase_invoice_total += tot
            gst_collected_purchase += gst
        else:
            sale_invoice_total += tot
            gst_collected_sales += gst

        invoice_records.append({
            "id": inv.id,
            "invoice_no": inv.invoice_no,
            "party_name": inv.party_name or inv.customer_name or "—",
            "date": inv.invoice_date.isoformat() if inv.invoice_date else "",
            "total_amount": tot,
            "taxable_amount": taxable,
            "gst_amount": gst,
            "type": inv.invoice_type or "SALES",
            "items": [{"description": it.description, "quantity": it.quantity, "rate": it.rate, "amount": it.amount} for it in inv.items]
        })

    records = []
    for e in entries:
        e_qty = float(e.quantity or 0)
        records.append({
            "id": e.id,
            "date": e.entry_date.isoformat() if e.entry_date else "",
            "shop_no": e.shop.shop_no if e.shop else "—",
            "shop_name": e.shop.name if e.shop and e.shop.name else "—",
            "box_type": e.box_type or "Cotton Box",
            "quantity": e_qty,
            "waste_kg": e.waste_kg or 0.0,
            "total_amount": e.total_amount or 0.0,
            "status": entry_status_map.get(e.id, "Unsold"),
            "invoice_no": entry_invoice_map.get(e.id, "—")
        })

    return {
        "date": start_dt.date().isoformat(),
        "purchase_invoice_total": purchase_invoice_total,
        "sale_invoice_total": sale_invoice_total,
        "gst_collected_sales": gst_collected_sales,
        "gst_collected_purchase": gst_collected_purchase,
        "total_stock": stock_data["total_stock"],
        "sold_stock": stock_data["sold_stock"],
        "balance_stock": stock_data["balance_stock"],
        "records": records,
        "invoices": invoice_records
    }

@app.get("/api/reports/range")
@app.get("/reports/range")
def get_reports_range(fromDate: str, toDate: str, db: Session = Depends(get_db)):
    try:
        start_dt = datetime.datetime.fromisoformat(fromDate)
        end_dt = datetime.datetime.fromisoformat(toDate) + datetime.timedelta(days=1)
    except Exception:
        start_dt = datetime.datetime.utcnow().date()
        end_dt = start_dt + datetime.timedelta(days=1)

    all_entries = db.query(EntryModel).options(joinedload(EntryModel.shop)).all()
    filtered_entries = [e for e in all_entries if e.entry_date and start_dt <= e.entry_date < end_dt]

    invoices = db.query(InvoiceModel).options(joinedload(InvoiceModel.items)).filter(
        InvoiceModel.invoice_date >= start_dt,
        InvoiceModel.invoice_date < end_dt
    ).all()

    purchase_invoice_total = sum([float(e.total_amount or 0.0) for e in filtered_entries])

    settings = db.query(SettingModel).all()
    settings_map = {s.key: s.value for s in settings}
    cgst_pct = float(settings_map.get("cgst_percent", 2.5))
    sgst_pct = float(settings_map.get("sgst_percent", 2.5))
    total_gst_pct = cgst_pct + sgst_pct

    purchase_gst_total = 0.0
    for e in filtered_entries:
        tot = float(e.total_amount or 0.0)
        taxable = float(e.taxable_amount or (tot / (1.0 + (total_gst_pct / 100.0)) if tot > 0 else 0.0))
        gst = max(0.0, tot - taxable)
        purchase_gst_total += gst

    sale_invoice_total = sum([float(inv.total_amount or 0.0) for inv in invoices if (inv.invoice_type or "").upper() not in ["PURCHASE", "PURCHASE_ENTRY"]])

    total_purchase_boxes = sum([float(e.quantity or 0) for e in all_entries])

    total_sold_boxes = 0.0
    for inv in invoices:
        inv_type = (inv.invoice_type or "").upper()
        if inv_type not in ["PURCHASE", "PURCHASE_ENTRY"]:
            if inv.items:
                for item in inv.items:
                    desc = (item.description or "").lower()
                    if "waste" in desc or "weight" in desc:
                        continue
                    total_sold_boxes += float(item.quantity or 0)

    balance_boxes = total_purchase_boxes - total_sold_boxes

    return {
        "total_stock": total_purchase_boxes,
        "sold_stock": total_sold_boxes,
        "balance_stock": balance_boxes,
        "purchase_invoice_total": purchase_invoice_total,
        "sale_invoice_total": sale_invoice_total,
        "purchase_gst": purchase_gst_total
    }

# --- WASTE ANALYTICS ENDPOINTS ---

@app.get("/api/analytics/waste")
@app.get("/analytics/waste")
def get_waste_analytics(db: Session = Depends(get_db)):
    shops = db.query(ShopModel).all()
    entries = db.query(EntryModel).all()

    total_waste_kg = sum([e.waste_kg or 0.0 for e in entries])
    total_boxes = sum([e.quantity or 0 for e in entries])

    shop_waste = {}
    shop_boxes = {}
    for e in entries:
        sid = e.shop_id
        if sid:
            shop_waste[sid] = shop_waste.get(sid, 0.0) + (e.waste_kg or 0.0)
            shop_boxes[sid] = shop_boxes.get(sid, 0) + (e.quantity or 0)

    breakdown = []
    for s in shops:
        breakdown.append({
            "shop_id": s.id,
            "shop_no": s.shop_no,
            "shop_name": s.name,
            "total_waste_kg": shop_waste.get(s.id, 0.0),
            "total_boxes": shop_boxes.get(s.id, 0)
        })

    return {
        "total_waste_kg": total_waste_kg,
        "total_boxes": total_boxes,
        "breakdown": breakdown,
        "by_shop": breakdown
    }


# --- EXPENSE ENDPOINTS ---

@app.get("/api/expenses")
@app.get("/expenses")
def get_expenses(
    start: Optional[str] = None,
    end: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(ExpenseModel)

    if start:
        try:
            start_dt = datetime.datetime.fromisoformat(start)
            query = query.filter(ExpenseModel.expense_date >= start_dt)
        except Exception:
            pass

    if end:
        try:
            end_dt = datetime.datetime.fromisoformat(end) + datetime.timedelta(days=1)
            query = query.filter(ExpenseModel.expense_date < end_dt)
        except Exception:
            pass

    if category:
        query = query.filter(ExpenseModel.category.ilike(f"%{category}%"))

    expenses = query.order_by(ExpenseModel.expense_date.desc()).all()

    result = []
    total_expenses = 0.0
    for e in expenses:
        amt = e.amount or 0.0
        total_expenses += amt
        result.append({
            "id": e.id,
            "category": e.category,
            "amount": amt,
            "expense_date": e.expense_date.isoformat() if e.expense_date else None,
            "notes": e.notes
        })

    total_revenue = db.query(func.coalesce(func.sum(InvoiceModel.total_amount), 0.0)).filter(InvoiceModel.invoice_type == "SALES").scalar() or 0.0
    net_profit = total_revenue - total_expenses

    return {
        "expenses": result,
        "total_revenue": float(total_revenue),
        "total_expenses": float(total_expenses),
        "net_profit": float(net_profit)
    }


@app.post("/api/expenses")
@app.post("/expenses")
def create_expense(payload: ExpenseCreate, db: Session = Depends(get_db)):
    if payload.expense_date:
        try:
            exp_dt = datetime.datetime.fromisoformat(payload.expense_date.replace("Z", "+00:00"))
        except Exception:
            exp_dt = datetime.datetime.utcnow()
    else:
        exp_dt = datetime.datetime.utcnow()

    new_expense = ExpenseModel(
        category=payload.category or "Auto Rent",
        amount=payload.amount,
        expense_date=exp_dt,
        notes=payload.notes
    )

    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)

    return {"message": "Expense created successfully", "id": new_expense.id}


@app.delete("/api/expenses/{expense_id}")
@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = db.query(ExpenseModel).filter(ExpenseModel.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(expense)
    db.commit()
    return {"message": "Expense deleted successfully"}


# --- COMPANIES ENDPOINT ---
@app.get("/api/companies")
@app.get("/companies")
def get_companies_list(db: Session = Depends(get_db)):
    shops = db.query(ShopModel).all()
    invoices = db.query(InvoiceModel).all()
    company_dict = {}

    for s in shops:
        company_dict[s.name] = {
            "name": s.name,
            "location": s.location or s.district or "—",
            "contact": s.contact or "—",
            "supervisor": s.supervisor or "—"
        }

    for inv in invoices:
        name = inv.party_name or inv.customer_name
        if name and name not in company_dict:
            company_dict[name] = {
                "name": name,
                "location": inv.address or "—",
                "contact": inv.mobile or "—",
                "supervisor": inv.supervisor or "—"
            }

    return list(company_dict.values())


# --- SETTINGS ENDPOINT ---
@app.get("/api/settings")
@app.get("/settings")
def get_all_settings(db: Session = Depends(get_db)):
    settings = db.query(SettingModel).all()
    settings_map = {s.key: s.value for s in settings}
    clean_ob, _ = _compute_clean_opening_balance(db)
    return {
        "cgst_percent": float(settings_map.get("cgst_percent", 2.5)),
        "sgst_percent": float(settings_map.get("sgst_percent", 2.5)),
        "opening_balance": clean_ob
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
