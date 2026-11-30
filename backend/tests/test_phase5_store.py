import uuid
from datetime import date

import pytest


def _uid() -> str:
    return uuid.uuid4().hex[:8]


def _login(client, email="admin@as.com", password="User@123"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r


def _enable_store(client, vendor_id=1, enabled=True):
    client.post("/api/auth/logout")
    _login(client, "superadmin@as.com")
    r = client.patch(
        f"/api/platform/vendors/{vendor_id}/store",
        json={"store_enabled": enabled},
    )
    assert r.status_code == 200, r.text
    client.post("/api/auth/logout")


def _headers(slug="as-demo"):
    return {"x-vendor-slug": slug}


@pytest.mark.usefixtures("db_ready")
def test_store_gate_and_catalog(client):
    _enable_store(client, enabled=False)
    r = client.get("/api/store/products", headers=_headers())
    assert r.status_code == 403

    _enable_store(client, enabled=True)
    r = client.get("/api/store/meta", headers=_headers())
    assert r.status_code == 200
    assert r.json()["data"]["slug"] == "as-demo"

    _login(client)
    suf = _uid()
    item = client.post(
        "/api/items",
        json={
            "code": f"ONL{suf}",
            "name": f"Online {suf}",
            "sale_price": 118,
            "is_online_sale": True,
            "sale_price_includes_gst": True,
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["data"]["id"]

    client.post("/api/auth/logout")
    products = client.get("/api/store/products", headers=_headers())
    assert products.status_code == 200
    codes = {p["code"] for p in products.json()["data"]["data"]}
    assert f"ONL{suf}" in codes

    detail = client.get(f"/api/store/products/{item_id}", headers=_headers())
    assert detail.status_code == 200
    assert detail.json()["data"]["id"] == item_id


@pytest.mark.usefixtures("db_ready")
def test_store_products_filters_and_pagination(client):
    _enable_store(client, enabled=True)
    _login(client)
    suf = _uid()

    cheap = client.post(
        "/api/items",
        json={
            "code": f"CHP{suf}",
            "name": f"Cheap Napkin {suf}",
            "sale_price": 50,
            "category": "NAPKINS",
            "is_online_sale": True,
        },
    )
    assert cheap.status_code == 201, cheap.text
    cheap_id = cheap.json()["data"]["id"]

    pricey = client.post(
        "/api/items",
        json={
            "code": f"PRC{suf}",
            "name": f"Pricey Towel {suf}",
            "sale_price": 500,
            "category": "TOWELS",
            "is_online_sale": True,
        },
    )
    assert pricey.status_code == 201, pricey.text
    pricey_id = pricey.json()["data"]["id"]

    client.post("/api/auth/logout")
    email = f"filt_{suf}@example.com"
    reg = client.post(
        "/api/store/auth/register",
        headers=_headers(),
        json={"email": email, "password": "User@123", "name": "Filter Buyer"},
    )
    assert reg.status_code == 201, reg.text
    _login(client, email)
    rev = client.post(
        f"/api/store/products/{cheap_id}/reviews",
        headers=_headers(),
        json={"rating": 5, "comment": "Nice"},
    )
    assert rev.status_code in (200, 201), rev.text
    client.post("/api/auth/logout")

    by_cat = client.get("/api/store/products?category=napkins", headers=_headers())
    assert by_cat.status_code == 200, by_cat.text
    body = by_cat.json()["data"]
    assert "NAPKINS" in body["categories"]
    codes = {p["code"] for p in body["data"]}
    assert f"CHP{suf}" in codes
    assert f"PRC{suf}" not in codes

    by_price = client.get(
        "/api/store/products?min_price=100&max_price=600",
        headers=_headers(),
    )
    assert by_price.status_code == 200
    price_codes = {p["code"] for p in by_price.json()["data"]["data"]}
    assert f"PRC{suf}" in price_codes
    assert f"CHP{suf}" not in price_codes

    by_search = client.get(
        f"/api/store/products?search=Cheap+Napkin+{suf}",
        headers=_headers(),
    )
    assert by_search.status_code == 200
    search_codes = {p["code"] for p in by_search.json()["data"]["data"]}
    assert f"CHP{suf}" in search_codes

    by_rating = client.get("/api/store/products?min_rating=4", headers=_headers())
    assert by_rating.status_code == 200
    rated = {p["code"]: p for p in by_rating.json()["data"]["data"]}
    assert f"CHP{suf}" in rated
    assert rated[f"CHP{suf}"]["avg_rating"] is not None
    assert rated[f"CHP{suf}"]["avg_rating"] >= 4
    assert f"PRC{suf}" not in rated

    page1 = client.get("/api/store/products?page=1&page_size=1", headers=_headers())
    assert page1.status_code == 200
    pag = page1.json()["data"]["pagination"]
    assert pag["page"] == 1
    assert pag["pageSize"] == 1
    assert pag["total"] >= 2
    assert pag["totalPages"] >= 2
    assert len(page1.json()["data"]["data"]) == 1

    default_ps = client.get("/api/store/products", headers=_headers())
    assert default_ps.status_code == 200
    assert default_ps.json()["data"]["pagination"]["pageSize"] == 50


@pytest.mark.usefixtures("db_ready")
def test_cod_checkout_and_offer(client):
    _enable_store(client, enabled=True)
    _login(client)
    suf = _uid()

    tax = client.post(
        "/api/tax-categories",
        json={"code": f"T{suf}", "name": "GST18", "gst_rate": 18},
    )
    tax_id = tax.json()["data"]["id"]
    item = client.post(
        "/api/items",
        json={
            "code": f"COD{suf}",
            "name": f"COD Item {suf}",
            "sale_price": 118,
            "cost_price": 50,
            "is_online_sale": True,
            "sale_price_includes_gst": True,
            "tax_category_id": tax_id,
        },
    )
    item_id = item.json()["data"]["id"]
    loc_id = client.get("/api/locations").json()["data"][0]["id"]
    client.post(
        "/api/stock",
        json={"item_id": item_id, "location_id": loc_id, "quantity_on_hand": 50},
    )
    offer = client.post(
        "/api/offers",
        json={
            "code": f"OFF{suf}",
            "discount_amount": 10,
            "sales_channel": "ECOMMERCE",
            "customer_type": "CUSTOMER",
            "is_active": True,
        },
    )
    assert offer.status_code == 201, offer.text

    # Register store customer
    client.post("/api/auth/logout")
    email = f"cust_{suf}@example.com"
    reg = client.post(
        "/api/store/auth/register",
        headers=_headers(),
        json={"email": email, "password": "User@123", "name": "Store Buyer"},
    )
    assert reg.status_code == 201, reg.text

    val = client.post(
        "/api/store/offers/validate",
        headers=_headers(),
        json={"code": f"OFF{suf}", "subtotal": 118, "item_ids": [item_id]},
    )
    assert val.status_code == 200, val.text
    assert val.json()["data"]["discount_amount"] == 10.0

    co = client.post(
        "/api/store/checkout/cod",
        headers=_headers(),
        json={
            "items": [{"item_id": item_id, "quantity": 1}],
            "offer_code": f"OFF{suf}",
            "address": {"street": "1 Main", "city": "Chennai", "state": "TN", "zip": "600001"},
        },
    )
    assert co.status_code == 201, co.text
    assert co.json()["data"]["payment_status"] == "UNPAID"
    assert co.json()["data"]["order_code"].startswith("SO-ECO-")

    stock = client.post("/api/auth/logout")
    _login(client)
    stock = client.get("/api/stock")
    qty = next(s["quantity_on_hand"] for s in stock.json()["data"]["data"] if s["item_id"] == item_id)
    assert qty == 49


@pytest.mark.usefixtures("db_ready")
def test_cart_preview_soft_fails_invalid_offer(client):
    """Invalid offer must not blank totals — return offer_error + priced cart."""
    _enable_store(client, enabled=True)
    suf = _uid()
    item = client.post(
        "/api/items",
        json={
            "sku": f"PV{suf}",
            "name": f"Preview Soft Offer {suf}",
            "sale_price": 200,
            "status": "ACTIVE",
            "is_sellable": True,
            "is_online_sale": True,
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["data"]["id"]
    loc_id = client.get("/api/locations").json()["data"][0]["id"]
    client.post(
        "/api/stock",
        json={"item_id": item_id, "location_id": loc_id, "quantity_on_hand": 10},
    )
    offer = client.post(
        "/api/offers",
        json={
            "code": f"MIN{suf}",
            "discount_amount": 10,
            "min_order_value": 500,
            "sales_channel": "ECOMMERCE",
            "is_active": True,
        },
    )
    assert offer.status_code == 201, offer.text

    preview = client.post(
        "/api/store/cart/preview",
        headers=_headers(),
        json={
            "items": [{"item_id": item_id, "quantity": 1}],
            "offer_code": f"MIN{suf}",
            "address": {"street": "1 Main", "city": "Chennai", "state": "TN", "zip": "600001"},
        },
    )
    assert preview.status_code == 200, preview.text
    data = preview.json()["data"]
    assert data["subtotal"] == 200
    assert data["discount"] == 0
    assert data["offer_code"] is None
    assert "Minimum order value" in (data.get("offer_error") or "")


@pytest.mark.usefixtures("db_ready")
def test_razorpay_mock_reserve_and_verify(client):
    _enable_store(client, enabled=True)
    _login(client)
    suf = _uid()
    item = client.post(
        "/api/items",
        json={
            "code": f"RZP{suf}",
            "name": f"RZP Item {suf}",
            "sale_price": 200,
            "is_online_sale": True,
            "sale_price_includes_gst": True,
        },
    )
    item_id = item.json()["data"]["id"]
    loc_id = client.get("/api/locations").json()["data"][0]["id"]
    client.post(
        "/api/stock",
        json={"item_id": item_id, "location_id": loc_id, "quantity_on_hand": 10},
    )

    client.post("/api/auth/logout")
    email = f"rzp_{suf}@example.com"
    client.post(
        "/api/store/auth/register",
        headers=_headers(),
        json={"email": email, "password": "User@123", "name": "RZP Buyer"},
    )

    create = client.post(
        "/api/store/checkout/razorpay/create",
        headers=_headers(),
        json={"items": [{"item_id": item_id, "quantity": 2}]},
    )
    assert create.status_code == 201, create.text
    data = create.json()["data"]
    assert data["mock"] is True
    # 2 × ₹200 (+ optional shipping from vendor settings)
    assert data["amount"] >= 40000
    assert data["amount"] % 100 == 0
    order_id = data["razorpay_order_id"]
    order_code = data["order_code"]

    # Reserved, not deducted
    client.post("/api/auth/logout")
    _login(client)
    stock = client.get("/api/stock")
    row = next(s for s in stock.json()["data"]["data"] if s["item_id"] == item_id)
    assert row["quantity_on_hand"] == 10
    assert row["quantity_reserved"] == 2

    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": email, "password": "User@123"})

    payment_id = f"pay_mock_{suf}"
    sig = client.get(
        f"/api/store/checkout/razorpay/mock-sign?order_id={order_id}&payment_id={payment_id}",
        headers=_headers(),
    )
    assert sig.status_code == 200
    signature = sig.json()["data"]["signature"]

    verify = client.post(
        "/api/store/checkout/razorpay/verify",
        headers=_headers(),
        json={
            "order_code": order_code,
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        },
    )
    assert verify.status_code == 200, verify.text
    assert verify.json()["data"]["payment_status"] == "PAID"

    # Idempotent second verify
    verify2 = client.post(
        "/api/store/checkout/razorpay/verify",
        headers=_headers(),
        json={
            "order_code": order_code,
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        },
    )
    assert verify2.status_code == 200

    client.post("/api/auth/logout")
    _login(client)
    stock = client.get("/api/stock")
    row = next(s for s in stock.json()["data"]["data"] if s["item_id"] == item_id)
    assert row["quantity_on_hand"] == 8
    assert row["quantity_reserved"] == 0


@pytest.mark.usefixtures("db_ready")
def test_pincode_lookup_and_cart_preview_zones(client):
    _enable_store(client, enabled=True)
    _login(client)
    suf = _uid()

    # Ensure interstate rate is configured and free_over won't wipe shipping
    ship = client.patch(
        "/api/vendor-settings/shipping",
        json={
            "ecommerce": {
                "enabled": True,
                "flat_rate": 60,
                "interstate_flat_rate": 120,
                "free_over_enabled": False,
                "eta_same_min": 2,
                "eta_same_max": 4,
                "eta_other_min": 5,
                "eta_other_max": 7,
            }
        },
    )
    assert ship.status_code == 200, ship.text

    tax = client.post(
        "/api/tax-categories",
        json={"code": f"GZ{suf}", "name": "GST12", "gst_rate": 12},
    )
    tax_id = tax.json()["data"]["id"]
    item = client.post(
        "/api/items",
        json={
            "code": f"GZ{suf}",
            "name": f"GST Zone {suf}",
            "sale_price": 112,
            "is_online_sale": True,
            "sale_price_includes_gst": True,
            "tax_category_id": tax_id,
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["data"]["id"]
    loc_id = client.get("/api/locations").json()["data"][0]["id"]
    client.post(
        "/api/stock",
        json={"item_id": item_id, "location_id": loc_id, "quantity_on_hand": 20},
    )

    pin_tn = client.get("/api/store/pincode/600001", headers=_headers())
    assert pin_tn.status_code == 200, pin_tn.text
    assert pin_tn.json()["data"]["state_code"] == "TN"

    pin_ka = client.get("/api/store/pincode/560001", headers=_headers())
    assert pin_ka.status_code == 200, pin_ka.text
    assert pin_ka.json()["data"]["state_code"] == "KA"

    preview_tn = client.post(
        "/api/store/cart/preview",
        headers=_headers(),
        json={
            "items": [{"item_id": item_id, "quantity": 1}],
            "address": {
                "street": "1 Main",
                "city": "Chennai",
                "state": "KA",
                "zip": "600001",
            },
        },
    )
    assert preview_tn.status_code == 200, preview_tn.text
    tn = preview_tn.json()["data"]
    assert tn["place_state"] == "TN"
    assert tn["same_state"] is True
    assert tn["shipping_charge"] == 60
    assert tn["delivery_zone"] == "same_state"
    assert tn["delivery_eta_min"] == 2
    assert tn["delivery_eta_max"] == 4
    assert tn["cgst_amount"] > 0
    assert tn["sgst_amount"] > 0
    assert tn["igst_amount"] == 0

    preview_ka = client.post(
        "/api/store/cart/preview",
        headers=_headers(),
        json={
            "items": [{"item_id": item_id, "quantity": 1}],
            "address": {
                "street": "1 MG Road",
                "city": "Bengaluru",
                "state": "TN",
                "zip": "560001",
            },
        },
    )
    assert preview_ka.status_code == 200, preview_ka.text
    ka = preview_ka.json()["data"]
    assert ka["place_state"] == "KA"
    assert ka["same_state"] is False
    assert ka["shipping_charge"] == 120
    assert ka["delivery_zone"] == "other_state"
    assert ka["delivery_eta_min"] == 5
    assert ka["delivery_eta_max"] == 7
    assert ka["igst_amount"] > 0
    assert ka["cgst_amount"] == 0
    assert ka["sgst_amount"] == 0


@pytest.mark.usefixtures("db_ready")
def test_login_with_phone_and_product_review(client):
    _enable_store(client, enabled=True)
    suf = _uid()
    email = f"rev_{suf}@example.com"
    phone = f"98{suf[:8]}"
    assert len(phone) == 10

    _login(client)
    item = client.post(
        "/api/items",
        json={
            "code": f"REV{suf}",
            "name": f"Review Item {suf}",
            "sale_price": 99,
            "is_online_sale": True,
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["data"]["id"]

    client.post("/api/auth/logout")
    reg = client.post(
        "/api/store/auth/register",
        headers=_headers(),
        json={
            "email": email,
            "password": "User@123",
            "name": "Reviewer",
            "phone": phone,
        },
    )
    assert reg.status_code == 201, reg.text

    client.post("/api/auth/logout")
    by_phone = client.post(
        "/api/auth/login",
        json={"email": phone, "password": "User@123"},
    )
    assert by_phone.status_code == 200, by_phone.text
    assert by_phone.json()["data"]["email"] == email

    client.post("/api/auth/logout")
    by_email = _login(client, email)
    assert by_email.status_code == 200

    created = client.post(
        f"/api/store/products/{item_id}/reviews",
        headers=_headers(),
        json={"rating": 5, "comment": "Great product"},
    )
    assert created.status_code in (200, 201), created.text
    assert created.json()["data"]["rating"] == 5

    listed = client.get(f"/api/store/products/{item_id}/reviews", headers=_headers())
    assert listed.status_code == 200, listed.text
    ratings = [r["rating"] for r in listed.json()["data"]]
    assert 5 in ratings

    client.post("/api/auth/logout")
    guest = client.post(
        f"/api/store/products/{item_id}/reviews",
        headers=_headers(),
        json={"rating": 4, "comment": "nope"},
    )
    assert guest.status_code in (401, 403)


@pytest.mark.usefixtures("db_ready")
def test_change_password(client):
    r = client.post("/api/auth/login", json={"email": "direct@as.com", "password": "User@123"})
    assert r.status_code == 200, r.text
    bad = client.post("/api/auth/change-password", json={"current_password": "wrong", "new_password": "User@456"})
    assert bad.status_code == 400
    ok = client.post("/api/auth/change-password", json={"current_password": "User@123", "new_password": "User@456"})
    assert ok.status_code == 200, ok.text
    client.post("/api/auth/logout")
    # restore original so other tests / demos keep working
    login_new = client.post("/api/auth/login", json={"email": "direct@as.com", "password": "User@456"})
    assert login_new.status_code == 200, login_new.text
    restore = client.post("/api/auth/change-password", json={"current_password": "User@456", "new_password": "User@123"})
    assert restore.status_code == 200, restore.text
