from django.urls import path
from .views.Currency.FxCurrencyPriceApi import FxCurrencyPriceApi
from .views.Api.FxOptionPriceApi import FxOptionPriceApi
from .views.Api.FxRiskCheckApi import FxRiskEngineApi
from .views.Api.FxOptionOrderApi import FxOptionOrderApi


urlpatterns = [
    path('currencyPrice', FxCurrencyPriceApi.as_view()),
    path('optionPrice', FxOptionPriceApi.as_view()),
    path('riskEngine', FxRiskEngineApi.as_view()),
    path('optionOrder', FxOptionOrderApi.as_view()),
]