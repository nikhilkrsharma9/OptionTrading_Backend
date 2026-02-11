from django.http import Http404
from django.shortcuts import render

API_PAGES = {
    "currency-price": {
        "title": "FX Spot Feed",
        "method": "GET",
        "path": "/currencyPrice",
        "fields": [],
    },
    "option-price": {
        "title": "Premium Calculator",
        "method": "POST",
        "path": "/optionPrice",
        "fields": [
            {"name": "spot_price", "type": "number", "step": "0.000001", "required": True},
            {"name": "strike_price", "type": "number", "step": "0.000001", "required": True},
            {"name": "days_to_expiry", "type": "number", "step": "1", "required": True},
            {"name": "risk_free_rate", "type": "number", "step": "0.0001", "required": True},
            {"name": "volatility", "type": "number", "step": "0.0001", "required": True},
            {"name": "option_type", "type": "select", "options": ["call", "put"], "required": True},
        ],
    },
    "risk-engine": {
        "title": "Risk Approval",
        "method": "POST",
        "path": "/riskEngine",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
            {"name": "currency_pair", "type": "text", "placeholder": "USDINR", "required": True},
            {"name": "option_type", "type": "select", "options": ["CALL", "PUT"], "required": True},
            {"name": "lot_quantity", "type": "number", "step": "1", "required": True},
            {"name": "contract_size", "type": "number", "step": "1", "required": True},
            {"name": "expiry_datetime", "type": "text", "placeholder": "2026-03-01T10:00:00+05:30", "required": True},
        ],
    },
    "option-order": {
        "title": "Execute Option Buy",
        "method": "POST",
        "path": "/optionOrder",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
            {"name": "currency_pair", "type": "text", "placeholder": "USDINR", "required": True},
            {"name": "option_type", "type": "select", "options": ["CALL", "PUT"], "required": True},
            {"name": "lot_quantity", "type": "number", "step": "1", "required": True},
            {"name": "expiry_datetime", "type": "text", "placeholder": "2026-03-01T10:00:00+05:30", "required": True},
        ],
    },
    "option-pnl": {
        "title": "Position PnL Monitor",
        "method": "GET",
        "path": "/optionPnL/{position_id}",
        "fields": [
            {"name": "position_id", "type": "number", "step": "1", "required": True},
        ],
    },
    "account-balance": {
        "title": "Account Balance",
        "method": "GET",
        "path": "/accountBalance/{user_id}",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
        ],
    },
    "account-ledger": {
        "title": "Ledger Statement",
        "method": "GET",
        "path": "/accountLedger/{user_id}",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
        ],
    },
    "account-deposit": {
        "title": "Deposit Funds",
        "method": "POST",
        "path": "/accountDeposit",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
        ],
    },
    "account-credit": {
        "title": "Credit Adjustment",
        "method": "POST",
        "path": "/accountCredit",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
            {"name": "reason", "type": "text", "placeholder": "ADMIN_CREDIT", "required": False},
        ],
    },
    "account-withdraw": {
        "title": "Withdraw Funds",
        "method": "POST",
        "path": "/accountWithdraw",
        "fields": [
            {"name": "user_id", "type": "number", "step": "1", "required": True},
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
        ],
    },
    "option-close": {
        "title": "Force Close Position",
        "method": "POST",
        "path": "/optionClose",
        "fields": [
            {"name": "position_id", "type": "number", "step": "1", "required": True},
        ],
    },
}


def crm_home(request):
    pages = []
    for api_key, config in API_PAGES.items():
        pages.append({
            "key": api_key,
            "title": config["title"],
            "method": config["method"],
            "path": config["path"],
        })
    return render(request, "crm_home.html", {"pages": pages, "active_page": "home"})


def crm_api_page(request, api_key: str):
    config = API_PAGES.get(api_key)
    if not config:
        raise Http404("API page not found")
    return render(
        request,
        "crm_api_page.html",
        {
            "api_key": api_key,
            "endpoint": config,
            "active_page": api_key,
        },
    )


def api_forms_page(request):
    return render(request, "api_forms.html", {"active_page": "api-forms"})
