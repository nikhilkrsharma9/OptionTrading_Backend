from django.urls import path
from .views.Currency.currencyPriceApi import CurrencyPriceApi
from .views.Api.optionPriceApi import OptionPriceApi
from .views.Api.riskCheckApi import RiskEngineApi
from .views.Api.optionOrderApi import FxOptionOrderApi
urlpatterns = [
    path('currencyPrice', CurrencyPriceApi.as_view(), name='currencyPrice'),
    path('optionPrice', OptionPriceApi.as_view()),
    path('riskEngine', RiskEngineApi.as_view()),
    path('optionOrder', FxOptionOrderApi.as_view()),
]