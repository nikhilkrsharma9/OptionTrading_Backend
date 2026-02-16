from django.http import Http404
from django.shortcuts import redirect, render

from ..models import TradingUser

"""BUY side:
CALL -> win if close > strike
PUT  -> win if close < strike

SELL side:
CALL -> win if close <= strike (tie handled as no BUY win in your code path)
PUT  -> win if close >= strike"""

API_PAGES = {
    "currency-price": {
        "title": "FX Spot Feed",
        "method": "GET",
        "path": "/currencyPrice",
        "fields": [],
    },
    "option-price": {
        "title": "Payout Calculator",
        "method": "POST",
        "path": "/optionPrice",
        "fields": [
            {"name": "investment_amount", "type": "number", "step": "0.01", "required": True},
            {"name": "payout_percent", "type": "number", "step": "0.01", "required": True},
        ],
    },
    "risk-engine": {
        "title": "Risk Approval",
        "method": "POST",
        "path": "/riskEngine",
        "fields": [
            {"name": "currency_pair", "type": "text", "placeholder": "AUDUSD", "required": True},
            {"name": "trade_side", "type": "select", "options": ["BUY", "SELL"], "required": False},
            {"name": "option_type", "type": "select", "options": ["CALL", "PUT"], "required": True},
            {"name": "investment_amount", "type": "number", "step": "0.01", "required": True},
            {"name": "payout_percent", "type": "number", "step": "0.01", "required": False},
            {"name": "auto_close_duration", "type": "text", "placeholder": "1m or 300s", "required": False},
        ],
    },
    "option-order": {
        "title": "Execute Binary Option Trade",
        "method": "POST",
        "path": "/optionOrder",
        "fields": [
            {"name": "currency_pair", "type": "text", "placeholder": "AUDUSD", "required": True},
            {"name": "trade_side", "type": "select", "options": ["BUY", "SELL"], "required": False},
            {"name": "option_type", "type": "select", "options": ["CALL", "PUT"], "required": True},
            {"name": "investment_amount", "type": "number", "step": "0.01", "required": True},
            {"name": "payout_percent", "type": "number", "step": "0.01", "required": False},
            {"name": "auto_close_duration", "type": "text", "placeholder": "1m or 300s", "required": False},
        ],
    },
    "option-pnl": {
        "title": "Position Direction Monitor",
        "method": "GET",
        "path": "/optionPnL/{position_id}",
        "fields": [
            {"name": "position_id", "type": "number", "step": "1", "required": True},
        ],
    },
    "account-balance": {
        "title": "Account Balance",
        "method": "GET",
        "path": "/accountBalance",
        "fields": [],
    },
    "account-ledger": {
        "title": "Ledger Statement",
        "method": "GET",
        "path": "/accountLedger",
        "fields": [],
    },
    "account-deposit": {
        "title": "Deposit Funds",
        "method": "POST",
        "path": "/accountDeposit",
        "fields": [
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
        ],
    },
    "account-credit": {
        "title": "Credit Adjustment",
        "method": "POST",
        "path": "/accountCredit",
        "fields": [
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
            {"name": "reason", "type": "text", "placeholder": "ADMIN_CREDIT", "required": False},
        ],
    },
    "account-withdraw": {
        "title": "Withdraw Funds",
        "method": "POST",
        "path": "/accountWithdraw",
        "fields": [
            {"name": "amount", "type": "number", "step": "0.01", "required": True},
        ],
    },
}

def crm_home(request):
    if not request.session.get("trading_user_id"):
        return redirect("login")
    pages = []
    for api_key, config in API_PAGES.items():
        pages.append(
            {
                "key": api_key,
                "title": config["title"],
                "method": config["method"],
                "path": config["path"],
            }
        )
    return render(request, "crm_home.html", {"pages": pages, "active_page": "home"})


def crm_api_page(request, api_key: str):
    if not request.session.get("trading_user_id"):
        return redirect("login")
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
    if not request.session.get("trading_user_id"):
        return redirect("login")
    return render(request, "api_forms.html", {"active_page": "api-forms"})


def fake_login_page(request):
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        if username:
            user, _ = TradingUser.objects.get_or_create(username=username)
            request.session["trading_user_id"] = user.id
            request.session["trading_username"] = user.username
            return redirect("crm_home")
        return render(request, "login.html", {"error": "Username required"})
    return render(request, "login.html")


def fake_logout(request):
    request.session.pop("trading_user_id", None)
    request.session.pop("trading_username", None)
    return redirect("login")
