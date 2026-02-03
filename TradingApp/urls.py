from django.urls import path
from .views.currencyPriceApi import CurrencyPriceApi

urlpatterns = [
    path('currencyPrice', CurrencyPriceApi.as_view(), name='currencyPrice'),
]