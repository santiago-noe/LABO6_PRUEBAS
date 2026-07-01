# ============================================================
# LABO 6 - IS489 Pruebas y Aseguramiento de Calidad de Software
# TDD: Sistema de Procesamiento de Pagos
# Ciclo: ROJO -> VERDE -> REFACTORIZAR
# ============================================================

import pytest
from datetime import date, timedelta
from src.payment_processor import PaymentProcessor, Payment, Refund


# ============================================================
# BLOQUE 1 – Calculo de impuestos (IGV 18%)
# ============================================================

class TestTaxCalculation:
    def setup_method(self):
        self.processor = PaymentProcessor()

    def test_tax_on_standard_amount(self):
        """IGV del 18% sobre S/. 100 debe ser S/. 18.00"""
        tax = self.processor.calculate_tax(100.0)
        assert tax == pytest.approx(18.0)

    def test_tax_on_zero_amount(self):
        """Monto 0 genera impuesto 0"""
        tax = self.processor.calculate_tax(0.0)
        assert tax == 0.0

    def test_total_with_tax(self):
        """Total con IGV sobre S/. 200 debe ser S/. 236.00"""
        total = self.processor.total_with_tax(200.0)
        assert total == pytest.approx(236.0)

    def test_tax_on_decimal_amount(self):
        """IGV sobre S/. 55.50 debe ser S/. 9.99"""
        tax = self.processor.calculate_tax(55.50)
        assert tax == pytest.approx(9.99)

    def test_tax_exempt_product(self):
        """Productos exentos de impuesto tienen IGV = 0"""
        tax = self.processor.calculate_tax(100.0, tax_exempt=True)
        assert tax == 0.0

    def test_negative_amount_raises_error(self):
        """Monto negativo lanza ValueError"""
        with pytest.raises(ValueError, match="El monto no puede ser negativo"):
            self.processor.calculate_tax(-50.0)


# ============================================================
# BLOQUE 2 – Restricciones de pago
# ============================================================

class TestPaymentRestrictions:
    def setup_method(self):
        self.processor = PaymentProcessor()

    def test_payment_below_minimum_is_rejected(self):
        """Pago menor al monto minimo (S/. 1.00) debe rechazarse"""
        payment = Payment(amount=0.50, method="credit_card")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is False
        assert "monto minimo" in result.message.lower()

    def test_payment_at_minimum_is_accepted(self):
        """Pago exactamente en el minimo (S/. 1.00) debe aceptarse"""
        payment = Payment(amount=1.00, method="credit_card")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is True

    def test_payment_within_daily_limit(self):
        """Pago de S/. 4999 dentro del limite diario (S/. 5000) debe aceptarse"""
        payment = Payment(amount=4999.00, method="credit_card")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is True

    def test_payment_exceeds_daily_limit(self):
        """Pago que supera el limite diario (S/. 5000) debe rechazarse"""
        payment = Payment(amount=5001.00, method="credit_card")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is False
        assert "limite diario" in result.message.lower()

    def test_payment_at_daily_limit_is_accepted(self):
        """Pago exactamente en el limite diario (S/. 5000) debe aceptarse"""
        payment = Payment(amount=5000.00, method="credit_card")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is True

    def test_invalid_payment_method_is_rejected(self):
        """Metodo de pago no soportado debe rechazarse"""
        payment = Payment(amount=100.00, method="bitcoin")
        result = self.processor.validate_payment(payment)
        assert result.is_valid is False
        assert "metodo de pago" in result.message.lower()

    def test_valid_payment_methods(self):
        """credit_card, debit_card y cash son metodos validos"""
        for method in ["credit_card", "debit_card", "cash"]:
            payment = Payment(amount=100.00, method=method)
            result = self.processor.validate_payment(payment)
            assert result.is_valid is True, f"Metodo {method} deberia ser valido"


# ============================================================
# BLOQUE 3 – Politica de reembolsos
# ============================================================

class TestRefundPolicy:
    def setup_method(self):
        self.processor = PaymentProcessor()

    def test_full_refund_within_30_days(self):
        """Reembolso completo (100%) si han pasado menos de 30 dias"""
        purchase_date = date.today() - timedelta(days=10)
        refund = Refund(original_amount=200.0, purchase_date=purchase_date)
        result = self.processor.process_refund(refund)
        assert result.approved is True
        assert result.refund_amount == pytest.approx(200.0)

    def test_partial_refund_between_30_and_60_days(self):
        """Reembolso parcial (50%) entre 30 y 60 dias"""
        purchase_date = date.today() - timedelta(days=45)
        refund = Refund(original_amount=200.0, purchase_date=purchase_date)
        result = self.processor.process_refund(refund)
        assert result.approved is True
        assert result.refund_amount == pytest.approx(100.0)

    def test_no_refund_after_60_days(self):
        """Sin reembolso despues de 60 dias"""
        purchase_date = date.today() - timedelta(days=61)
        refund = Refund(original_amount=200.0, purchase_date=purchase_date)
        result = self.processor.process_refund(refund)
        assert result.approved is False
        assert result.refund_amount == 0.0
        assert "politica" in result.message.lower()

    def test_refund_on_day_30_is_full(self):
        """Reembolso en exactamente el dia 30 es completo (100%)"""
        purchase_date = date.today() - timedelta(days=30)
        refund = Refund(original_amount=300.0, purchase_date=purchase_date)
        result = self.processor.process_refund(refund)
        assert result.approved is True
        assert result.refund_amount == pytest.approx(300.0)

    def test_refund_on_day_60_is_partial(self):
        """Reembolso en exactamente el dia 60 es parcial (50%)"""
        purchase_date = date.today() - timedelta(days=60)
        refund = Refund(original_amount=400.0, purchase_date=purchase_date)
        result = self.processor.process_refund(refund)
        assert result.approved is True
        assert result.refund_amount == pytest.approx(200.0)

    def test_refund_negative_amount_raises_error(self):
        """Monto original negativo lanza ValueError"""
        purchase_date = date.today() - timedelta(days=5)
        refund = Refund(original_amount=-100.0, purchase_date=purchase_date)
        with pytest.raises(ValueError, match="El monto original no puede ser negativo"):
            self.processor.process_refund(refund)

    def test_future_purchase_date_raises_error(self):
        """Fecha de compra en el futuro lanza ValueError"""
        future_date = date.today() + timedelta(days=1)
        refund = Refund(original_amount=100.0, purchase_date=future_date)
        with pytest.raises(ValueError, match="La fecha de compra no puede ser futura"):
            self.processor.process_refund(refund)
