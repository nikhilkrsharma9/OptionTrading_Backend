class FxOptionPnLService:
    """
    FX Option PnL Service

    Rules:
    - Buyer max loss = premium paid
    - Profit only if option finishes ITM
    - PnL is always REALIZED at close / expiry
    """

    @staticmethod
    def calculate_position_pnl(
        *,
        option_type: str,
        spot_price: float,
        strike_price: float,
        contract_size: int,
        lot_quantity: int,
        total_premium_paid: float,
    ) -> float:
        """
        Returns REALIZED PnL for a BUY option position
        """

        # --------------------------------------------------
        # 1️⃣ Intrinsic value
        # --------------------------------------------------
        if option_type == "CALL":
            intrinsic_per_unit = max(spot_price - strike_price, 0)
        elif option_type == "PUT":
            intrinsic_per_unit = max(strike_price - spot_price, 0)
        else:
            raise Exception("Invalid option type")

        intrinsic_value = (
            intrinsic_per_unit * contract_size * lot_quantity
        )

        # --------------------------------------------------
        # 2️⃣ Buyer PnL
        # --------------------------------------------------
        pnl = intrinsic_value - total_premium_paid

        return round(pnl, 2)
