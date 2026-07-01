# ============================================================
# LABO 6 - IS489 | TDD: Sistema de Procesamiento de Pagos
# FASE VERDE: codigo minimo para pasar las pruebas
# FASE REFACTOR: luego se limpia y mejora la estructura
# ============================================================

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


# ── Constantes del dominio ──────────────────────────────────
TAX_RATE = 0.18
MINIMUM_PAYMENT = 1.00
DAILY_LIMIT = 5000.00
VALID_METHODS = {"credit_card", "debit_card", "cash"}
FULL_REFUND_DAYS = 30
PARTIAL_REFUND_DAYS = 60
PARTIAL_REFUND_RATE = 0.50


# ── Modelos de datos ────────────────────────────────────────

@dataclass
class Payment:
    amount: float
    method: str


@dataclass
class ValidationResult:
    is_valid: bool
    message: str = ""


@dataclass
class Refund:
    original_amount: float
    purchase_date: date


@dataclass
class RefundResult:
    approved: bool
    refund_amount: float
    message: str = ""


# ── Servicio principal ──────────────────────────────────────

class PaymentProcessor:

    # ── Calculo de impuestos ────────────────────────────────

    def calculate_tax(self, amount: float, tax_exempt: bool = False) -> float:
        if amount < 0:
            raise ValueError("El monto no puede ser negativo")
        if tax_exempt:
            return 0.0
        return round(amount * TAX_RATE, 2)

    def total_with_tax(self, amount: float, tax_exempt: bool = False) -> float:
        return round(amount + self.calculate_tax(amount, tax_exempt), 2)

    # ── Validacion de pagos ─────────────────────────────────

    def validate_payment(self, payment: Payment) -> ValidationResult:
        if payment.method not in VALID_METHODS:
            return ValidationResult(
                is_valid=False,
                message=f"Metodo de pago '{payment.method}' no soportado. Use: {', '.join(VALID_METHODS)}"
            )
        if payment.amount < MINIMUM_PAYMENT:
            return ValidationResult(
                is_valid=False,
                message=f"El monto no cumple el monto minimo de S/. {MINIMUM_PAYMENT:.2f}"
            )
        if payment.amount > DAILY_LIMIT:
            return ValidationResult(
                is_valid=False,
                message=f"El monto supera el limite diario de S/. {DAILY_LIMIT:.2f}"
            )
        return ValidationResult(is_valid=True, message="Pago valido")

    # ── Procesamiento de reembolsos ─────────────────────────

    def process_refund(self, refund: Refund) -> RefundResult:
        if refund.original_amount < 0:
            raise ValueError("El monto original no puede ser negativo")
        if refund.purchase_date > date.today():
            raise ValueError("La fecha de compra no puede ser futura")

        days_since_purchase = (date.today() - refund.purchase_date).days

        if days_since_purchase <= FULL_REFUND_DAYS:
            return RefundResult(
                approved=True,
                refund_amount=round(refund.original_amount, 2),
                message="Reembolso completo aprobado"
            )
        if days_since_purchase <= PARTIAL_REFUND_DAYS:
            return RefundResult(
                approved=True,
                refund_amount=round(refund.original_amount * PARTIAL_REFUND_RATE, 2),
                message="Reembolso parcial (50%) aprobado"
            )
        return RefundResult(
            approved=False,
            refund_amount=0.0,
            message="Reembolso rechazado: fuera de la politica de 60 dias"
        )
