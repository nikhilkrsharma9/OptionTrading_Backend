from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone

from ...serializers import AdminConfigUpdateSerializer
from ..Services.AdminConfigService import AdminConfigService


class AdminConfigApi(APIView):
    @staticmethod
    def _format_updated_at(value):
        if value is None:
            return None
        return timezone.localtime(value).strftime("%Y-%m-%d %H:%M:%S")

    def get(self, request):
        config = AdminConfigService.get_config()
        charge = float(config.admin_charge_percent)
        return Response(
            {
                "admin_charge_percent": charge,
                "admin_charge_percent_display": round(charge * 100, 4),
                "updated_at": self._format_updated_at(config.updated_at),
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request):
        try:
            serializer = AdminConfigUpdateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            charge = serializer.validated_data["admin_charge_percent"]
            config = AdminConfigService.get_config()
            config.admin_charge_percent = charge
            config.save(update_fields=["admin_charge_percent", "updated_at"])
            return Response(
                {
                    "message": "Admin charge updated",
                    "admin_charge_percent": float(config.admin_charge_percent),
                    "admin_charge_percent_display": round(float(config.admin_charge_percent) * 100, 4),
                    "updated_at": self._format_updated_at(config.updated_at),
                },
                status=status.HTTP_200_OK,
            )
        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

