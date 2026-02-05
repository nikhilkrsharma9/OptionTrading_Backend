from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..Services.FxOptionPricingService import FxOptionPricingService

class FxOptionPriceApi (APIView):
    def post(self, request):
        try:
            spot_price = float(request.data["spot_price"])
            strike_price = float(request.data["strike_price"])
            days_to_expiry = int(request.data["days_to_expiry"])
            risk_free_rate = float(request.data["risk_free_rate"])
            volatility = float(request.data["volatility"])
            option_type = request.data["option_type"].lower()
            
            if days_to_expiry <= 0:
                return Response({"error": "Days to expiry must be positive"}, status=status.HTTP_400_BAD_REQUEST)
            
            if option_type == "call":
                premium = FxOptionPricingService.price_call_option(spot_price, strike_price, days_to_expiry, risk_free_rate, volatility)
            else:
                premium = FxOptionPricingService.price_put_option(spot_price,strike_price,days_to_expiry, risk_free_rate, volatility)
            return Response({"premium": premium})
        except KeyError as e:
            return Response({"error": f"Missing required field: {e}"}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({"error": f"Invalid data format: {e}"}, status=status.HTTP_400_BAD_REQUEST)
        except ZeroDivisionError:
            return Response({"error": "Math error: Division by zero (check volatility or expiry)"}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as error:
            return Response({"error": str(error)}, status = status.HTTP_400_BAD_REQUEST)