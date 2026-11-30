from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import AuthUser
from app.api.serialize import row
from app.api.vendor_scope import perm
from app.core.pagination import apply_page, pagination_meta, parse_page_size
from app.core.responses import error, success
from app.core.security import hash_password
from app.db import get_db
from app.models import User
from app.services.password_reset import issue_reset_token, send_reset_email

router = APIRouter(prefix="/users", tags=["users"])
FIELDS = ["id", "email", "name", "role", "status", "vendor_id", "phone"]
STAFF_ROLES = {"ADMIN", "MANAGER", "STAFF"}


class UserIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8)
    role: str = "STAFF"
    phone: str | None = None
    status: str = "ACTIVE"


class UserPatch(BaseModel):
    name: str | None = None
    role: str | None = None
    phone: str | None = None
    status: str | None = None


@router.get("")
def list_users(
    search: str | None = None,
    role: str | None = None,
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: str = Query("50"),
    ctx: tuple[AuthUser, int] = Depends(perm("users.read")),
    db: Session = Depends(get_db),
):
    _, vendor_id = ctx
    limit = parse_page_size(page_size)
    q = select(User).where(User.vendor_id == vendor_id)
    if role:
        q = q.where(User.role == role.upper())
    if status:
        q = q.where(User.status == status.upper())
    if search:
        like = f"%{search.strip()}%"
        q = q.where(
            or_(
                User.name.ilike(like),
                User.email.ilike(like),
                User.phone.ilike(like),
            )
        )
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(apply_page(q.order_by(User.id), page, limit)).all()
    return success(
        "Users fetched",
        {
            "data": [row(u, FIELDS) for u in rows],
            "pagination": pagination_meta(page, limit, total),
        },
    )


@router.post("")
def create_user(body: UserIn, ctx: tuple[AuthUser, int] = Depends(perm("users.write")), db: Session = Depends(get_db)):
    _, vendor_id = ctx
    role = body.role.upper()
    if role not in STAFF_ROLES:
        return error("Invalid role for vendor user", status_code=400)
    email = str(body.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        return error("Email already exists", status_code=409)
    u = User(
        email=email,
        name=body.name.strip(),
        role=role,
        status=body.status.upper(),
        phone=body.phone,
        vendor_id=vendor_id,
        password=hash_password(body.password),
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return success("Created", row(u, FIELDS), status_code=201)


@router.patch("/{user_id}")
def patch_user(user_id: int, body: UserPatch, ctx: tuple[AuthUser, int] = Depends(perm("users.write")), db: Session = Depends(get_db)):
    _, vendor_id = ctx
    u = db.get(User, user_id)
    if not u or u.vendor_id != vendor_id:
        return error("Not found", status_code=404)
    data = body.model_dump(exclude_unset=True)
    if "role" in data and data["role"]:
        role = data["role"].upper()
        if role not in STAFF_ROLES:
            return error("Invalid role", status_code=400)
        data["role"] = role
    if "status" in data and data["status"]:
        status = data["status"].upper()
        if status not in ("ACTIVE", "INACTIVE"):
            return error("Invalid status", status_code=400)
        data["status"] = status
    for k, v in data.items():
        setattr(u, k, v)
    db.commit()
    db.refresh(u)
    return success("Updated", row(u, FIELDS))


@router.post("/{user_id}/send-password-reset")
def send_password_reset(
    user_id: int,
    ctx: tuple[AuthUser, int] = Depends(perm("users.write")),
    db: Session = Depends(get_db),
):
    """Soft admin reset: email a one-time link; user sets the new password themselves."""
    _, vendor_id = ctx
    u = db.get(User, user_id)
    if not u or u.vendor_id != vendor_id:
        return error("Not found", status_code=404)
    if u.status != "ACTIVE":
        return error("Activate the user before sending a reset link", status_code=400)
    raw = issue_reset_token(db, u)
    sent = send_reset_email(u, raw)
    if not sent:
        db.rollback()
        return error("Could not send email — check SMTP settings", status_code=503)
    db.commit()
    return success("Password reset email sent", {"email": u.email})
