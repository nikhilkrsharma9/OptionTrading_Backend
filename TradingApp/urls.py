from django.urls import path
from django.views.generic import TemplateView
from .views.crm_views import crm_home, crm_api_page
from .views.Api.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionOrderApi import FxOptionOrderApi
from .views.Api.FxOptionPnLApi import FxOptionPnLApi
from .views.Api.FxAccountBalanceApi import AccountBalanceApi
from .views.Api.AccountLedgerApi import AccountLedgerApi
from .views.Api.DepositApi import DepositApi
from .views.Api.CreditApi import CreditApi
from .views.Api.WithdrawApi import WithdrawApi
from .views.Api.FxOptionCloseApi import FxOptionCloseApi




urlpatterns = [
    path("crm", crm_home),
    path("crm/<slug:api_key>", crm_api_page),
    path("apiForms", TemplateView.as_view(template_name="api_forms.html")),
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionOrder', FxOptionOrderApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
    path('accountBalance/<int:user_id>', AccountBalanceApi.as_view()),
    path('accountLedger/<int:user_id>', AccountLedgerApi.as_view()),
    path('accountDeposit',DepositApi.as_view()),
    path('accountCredit',CreditApi.as_view()),
    path('accountWithdraw',WithdrawApi.as_view()),
    path('optionClose',FxOptionCloseApi.as_view()),

]
