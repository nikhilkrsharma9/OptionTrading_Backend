from django.urls import path

# ===========================================================================
#                               TEMPLATES
# ===========================================================================
from .views.crm_views import api_forms_page, crm_api_page, crm_home, fake_login_page, fake_logout
urlpatterns = [
    path("", fake_login_page, name="login"),
    path("login", fake_login_page),
    path("login/", fake_login_page),
    path("logout", fake_logout, name="logout"),
    path("logout/", fake_logout),
    path("crm", crm_home, name="crm_home"),
    path("crm/<slug:api_key>", crm_api_page, name="crm_api_page"),
    path("apiForms", api_forms_page, name="api_forms"),
]

# ===========================================================================
#                               PRICE ENGINE
# ===========================================================================
from .views.Api.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionPnLApi import FxOptionPnLApi
urlpatterns += [
    path('api/currencyPrice', FxCurrencyPriceApi.as_view()),
    path('api/currencyPrice/', FxCurrencyPriceApi.as_view()),
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('currencyPrice/', FxCurrencyPriceApi.as_view()),
    path('api/optionPrice', FxOptionPriceApi.as_view()),
    path('api/optionPrice/', FxOptionPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('optionPrice/', FxOptionPriceApi.as_view()),
    path('api/riskEngine', FxRiskEngineApi.as_view()),
    path('api/riskEngine/', FxRiskEngineApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('riskEngine/', FxRiskEngineApi.as_view()),
    path('api/optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
    path('api/optionPnL/<int:position_id>/', FxOptionPnLApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
    path('optionPnL/<int:position_id>/', FxOptionPnLApi.as_view()),
]

# ===========================================================================
#                               PUT / CALL (Open + close Trades)
# ===========================================================================
from .views.Api.FxOptionOrderApi import FxOptionOrderApi
urlpatterns += [
        path('api/optionOrder', FxOptionOrderApi.as_view()),
        path('api/optionOrder/', FxOptionOrderApi.as_view()),
        path('optionOrder', FxOptionOrderApi.as_view()),
        path('optionOrder/', FxOptionOrderApi.as_view()),
]

# ===========================================================================
#                               BALANCE OPERATION
# ===========================================================================
from .views.Api.FxAccountBalanceApi import AccountBalanceApi
from .views.Api.AccountLedgerApi import AccountLedgerApi
from .views.Api.DepositApi import DepositApi
from .views.Api.CreditApi import CreditApi
from .views.Api.WithdrawApi import WithdrawApi
from .views.Api.FakeLoginApi import FakeLoginApi, FakeLogoutApi, SessionInfoApi
urlpatterns += [
    path('api/login', FakeLoginApi.as_view()),
    path('api/login/', FakeLoginApi.as_view()),
    path('api/logout', FakeLogoutApi.as_view()),
    path('api/logout/', FakeLogoutApi.as_view()),
    path('api/session', SessionInfoApi.as_view()),
    path('api/session/', SessionInfoApi.as_view()),
    path('fakeLogin', FakeLoginApi.as_view()),
    path('fakeLogin/', FakeLoginApi.as_view()),
    path('api/accountBalance', AccountBalanceApi.as_view()),
    path('api/accountBalance/', AccountBalanceApi.as_view()),
    path('accountBalance', AccountBalanceApi.as_view()),
    path('accountBalance/', AccountBalanceApi.as_view()),
    path('api/accountLedger', AccountLedgerApi.as_view()),
    path('api/accountLedger/', AccountLedgerApi.as_view()),
    path('accountLedger', AccountLedgerApi.as_view()),
    path('accountLedger/', AccountLedgerApi.as_view()),
    path('api/accountDeposit', DepositApi.as_view()),
    path('api/accountDeposit/', DepositApi.as_view()),
    path('accountDeposit', DepositApi.as_view()),
    path('accountDeposit/', DepositApi.as_view()),
    path('api/accountCredit', CreditApi.as_view()),
    path('api/accountCredit/', CreditApi.as_view()),
    path('accountCredit', CreditApi.as_view()),
    path('accountCredit/', CreditApi.as_view()),
    path('api/accountWithdraw', WithdrawApi.as_view()),
    path('api/accountWithdraw/', WithdrawApi.as_view()),
    path('accountWithdraw', WithdrawApi.as_view()),
    path('accountWithdraw/', WithdrawApi.as_view()),
]
