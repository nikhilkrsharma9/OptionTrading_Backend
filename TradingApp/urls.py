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
#                               MARKET / PRICE APIs
# ===========================================================================
from .views.market_api import (
    FxCurrencyPriceApi, FxOptionPriceApi,
    ReusableFxTickHistoryApi, ReusableFxTickLatestApi, TiingoFxIngestApi,
)
urlpatterns += [
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('reusableFxTickHistory', ReusableFxTickHistoryApi.as_view()),
    path('reusableFxTickLatest', ReusableFxTickLatestApi.as_view()),
    path('tiingoIngest', TiingoFxIngestApi.as_view()),
]

# ===========================================================================
#                               TRADING APIs
# ===========================================================================
from .views.trading_api import (
    FxRiskEngineApi, FxOptionOrderApi, FxOptionPnLApi,
    FxOpenTradesApi, FxClosedTradesApi,
)
urlpatterns += [
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionOrder', FxOptionOrderApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
    path('openTrades', FxOpenTradesApi.as_view()),
    path('closedTrades', FxClosedTradesApi.as_view()),

]

# ===========================================================================
#                               ACCOUNT APIs
# ===========================================================================
from .views.account_api import (
    FakeLoginApi, FakeLogoutApi, SessionInfoApi,
    AccountBalanceApi, AccountLedgerApi,
    DepositApi, CreditApi, WithdrawApi, AdminConfigApi,
)
urlpatterns += [
    path('adminConfig', AdminConfigApi.as_view()),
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
