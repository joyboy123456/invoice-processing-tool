"""Test decimal safety in aggregation."""
from decimal import Decimal

from invoice import InvoiceExtraction, aggregate_invoices


def test_floating_point_precision():
    """Test that Decimal prevents floating-point precision issues."""
    print("=== Testing Decimal Safety ===\n")

    # Classic floating-point problem: 0.1 + 0.2 != 0.3
    print("Standard floating-point arithmetic:")
    print(f"  0.1 + 0.2 = {0.1 + 0.2}")
    print(f"  Expected: 0.3")
    print(f"  Match: {0.1 + 0.2 == 0.3}")

    # Using Decimal avoids this
    print("\nUsing Decimal:")
    d1 = Decimal("0.1")
    d2 = Decimal("0.2")
    result = d1 + d2
    print(f"  Decimal('0.1') + Decimal('0.2') = {result}")
    print(f"  Expected: 0.3")
    print(f"  Match: {result == Decimal('0.3')}")

    # Test with invoice aggregation
    print("\n=== Testing Invoice Aggregation Precision ===\n")

    invoices = [
        InvoiceExtraction(
            document_id="INV-1",
            vendor="Vendor A",
            category="Services",
            amount=Decimal("0.10"),
            currency="USD",
        ),
        InvoiceExtraction(
            document_id="INV-2",
            vendor="Vendor B",
            category="Services",
            amount=Decimal("0.20"),
            currency="USD",
        ),
    ]

    aggregation = aggregate_invoices(invoices)

    print(f"Invoice 1 amount: {invoices[0].amount}")
    print(f"Invoice 2 amount: {invoices[1].amount}")
    print(f"Aggregated total: {aggregation.usage_total}")
    print(f"Expected: 0.30")
    print(f"Match: {aggregation.usage_total == Decimal('0.30')}")

    assert aggregation.usage_total == Decimal("0.30"), "Decimal precision failed"
    print("\n✓ Decimal safety verified")

    # Test rounding behavior
    print("\n=== Testing Rounding Behavior ===\n")

    invoices_with_rounding = [
        InvoiceExtraction(
            document_id="INV-3",
            vendor="Vendor C",
            category="Products",
            amount=Decimal("10.125"),  # Should round to 10.13
            currency="USD",
        ),
        InvoiceExtraction(
            document_id="INV-4",
            vendor="Vendor D",
            category="Products",
            amount=Decimal("20.124"),  # Should round to 20.12
            currency="USD",
        ),
    ]

    aggregation = aggregate_invoices(invoices_with_rounding)

    print("Original amounts:")
    print(f"  INV-3: 10.125")
    print(f"  INV-4: 20.124")

    print("\nRounded amounts (2 decimal places):")
    print(f"  INV-3: {aggregation.invoices[0].amount_decimal}")
    print(f"  INV-4: {aggregation.invoices[1].amount_decimal}")

    assert aggregation.invoices[0].amount_decimal == Decimal("10.13"), "Rounding failed for INV-3"
    assert aggregation.invoices[1].amount_decimal == Decimal("20.12"), "Rounding failed for INV-4"

    print(f"\nAggregated total: {aggregation.usage_total}")
    print(f"Expected: 30.25 (10.13 + 20.12)")
    assert aggregation.usage_total == Decimal("30.25"), "Total calculation failed"

    print("\n✓ Rounding behavior correct")

    # Test subsidy calculation
    print("\n=== Testing Subsidy Calculation ===\n")

    subsidy = Decimal("10.50")
    aggregation_with_subsidy = aggregate_invoices(invoices_with_rounding, subsidy_amount=subsidy)

    print(f"Usage total: {aggregation_with_subsidy.usage_total}")
    print(f"Subsidy: {aggregation_with_subsidy.subsidy_amount}")
    print(f"Reimbursement: {aggregation_with_subsidy.reimbursement_total}")
    print(f"Expected reimbursement: {Decimal('30.25') - Decimal('10.50')}")

    expected_reimbursement = Decimal("19.75")
    assert aggregation_with_subsidy.reimbursement_total == expected_reimbursement, "Subsidy calculation failed"

    print("\n✓ Subsidy calculation correct")

    # Test currency validation
    print("\n=== Testing Currency Validation ===\n")

    mixed_currency_invoices = [
        InvoiceExtraction(
            document_id="INV-5",
            vendor="Vendor E",
            category="Services",
            amount=Decimal("100.00"),
            currency="USD",
        ),
        InvoiceExtraction(
            document_id="INV-6",
            vendor="Vendor F",
            category="Services",
            amount=Decimal("100.00"),
            currency="EUR",
        ),
    ]

    try:
        aggregate_invoices(mixed_currency_invoices)
        print("ERROR: Should have raised ValueError for mixed currencies")
        assert False, "Mixed currencies should raise error"
    except ValueError as e:
        print(f"✓ Correctly rejected mixed currencies: {e}")

    print("\n=== All Decimal Safety Tests Passed ===")


if __name__ == "__main__":
    test_floating_point_precision()
