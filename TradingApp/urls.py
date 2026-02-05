from django.urls import path
from .views.Currency.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionOrderApi import FxOptionOrderApi
from .views.Api.FxOptionPnLApi import FxOptionPnLApi



urlpatterns = [
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionOrder', FxOptionOrderApi.as_view()),
    path('optionPnL/<int:position_id>', FxOptionPnLApi.as_view()),
]