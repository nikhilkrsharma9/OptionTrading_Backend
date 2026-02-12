from django.urls import path

# ===========================================================================
#                               TEMPLATES
# ===========================================================================
from .views.crm_views import api_forms_page, crm_api_page, crm_home
urlpatterns = [
    path("crm", crm_home),
    path("crm/<slug:api_key>", crm_api_page),
    path("apiForms", api_forms_page),
]

# ===========================================================================
#                               PRICE ENGINE
# ===========================================================================
from .views.Api.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionPnLApi import FxOptionPnLApi
urlpatterns += [
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
]

# ===========================================================================
#                               PUT / CALL (Open + close Trades)
# ===========================================================================
from .views.Api.FxOptionCloseApi import FxOptionCloseApi
from .views.Api.FxOptionOrderApi import FxOptionOrderApi
urlpatterns += [
        path('optionClose', FxOptionCloseApi.as_view()),
        path('optionOrder', FxOptionOrderApi.as_view()),
]

# ===========================================================================
#                               BALANCE OPERATION
# ===========================================================================
from .views.Api.FxAccountBalanceApi import AccountBalanceApi
from .views.Api.AccountLedgerApi import AccountLedgerApi
from .views.Api.DepositApi import DepositApi
from .views.Api.CreditApi import CreditApi
from .views.Api.WithdrawApi import WithdrawApi
urlpatterns += [
    path('accountBalance/<int:user_id>', AccountBalanceApi.as_view()),
    path('accountLedger/<int:user_id>', AccountLedgerApi.as_view()),
    path('accountDeposit', DepositApi.as_view()),
    path('accountCredit', CreditApi.as_view()),
    path('accountWithdraw', WithdrawApi.as_view()),
]