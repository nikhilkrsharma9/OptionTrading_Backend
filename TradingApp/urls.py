from django.urls import path

# ===========================================================================
#                               TEMPLATES
# ===========================================================================
from .views.crm_views import api_forms_page, crm_api_page, crm_home, fake_login_page, fake_logout, live_feed_page
urlpatterns = [
    path("", fake_login_page, name="login"),
    path("login", fake_login_page),
    path("logout", fake_logout, name="logout"),
    path("crm", crm_home, name="crm_home"),
    path("crm/", crm_home),
    path("crm/live-feed", live_feed_page, name="live_feed"),
    path("crm/live-feed/", live_feed_page),
    path("crm/<slug:api_key>", crm_api_page, name="crm_api_page"),
    path("crm/<slug:api_key>/", crm_api_page),
    path("apiForms", api_forms_page, name="api_forms"),
]

# ===========================================================================
#                               PRICE ENGINE
# ===========================================================================
from .views.Api.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionPnLApi import FxOptionPnLApi
from .views.Api.FxClosedTradesApi import FxClosedTradesApi
from .views.Api.FxOpenTradesApi import FxOpenTradesApi
from .views.Api.AdminConfigApi import AdminConfigApi
from .views.Api.ReusableFxTickChartApi import ReusableFxTickHistoryApi, ReusableFxTickLatestApi
from .views.Api.TiingoFxIngestApi import TiingoFxIngestApi
urlpatterns += [
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
    path('openTrades', FxOpenTradesApi.as_view()),
    path('closedTrades', FxClosedTradesApi.as_view()),
    path('adminConfig', AdminConfigApi.as_view()),
    path('reusableFxTickHistory', ReusableFxTickHistoryApi.as_view()),
    path('reusableFxTickLatest', ReusableFxTickLatestApi.as_view()),
    path('tiingoIngest', TiingoFxIngestApi.as_view()),
]

# ===========================================================================
#                               PUT / CALL (Open + close Trades)
# ===========================================================================
from .views.Api.FxOptionOrderApi import FxOptionOrderApi
urlpatterns += [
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
from .views.Api.FakeLoginApi import FakeLoginApi, FakeLogoutApi, SessionInfoApi
urlpatterns += [
    path('fakeLogin', FakeLoginApi.as_view()),
    path('accountBalance', AccountBalanceApi.as_view()),
    path('accountLedger', AccountLedgerApi.as_view()),
    path('accountDeposit', DepositApi.as_view()),
    path('accountCredit', CreditApi.as_view()),
    path('accountWithdraw', WithdrawApi.as_view()),
    path('loginApi', FakeLoginApi.as_view()),
    path('logoutApi', FakeLogoutApi.as_view()),
    path('sessionInfo', SessionInfoApi.as_view()),
]
