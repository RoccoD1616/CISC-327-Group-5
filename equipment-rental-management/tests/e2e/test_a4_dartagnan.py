"""Assignment 4 E2E tests - Member A (D'Artagnan Passailaigue).

Workflows owned by Member A, both on the Rentals page (/ui/rentals):
    1. Success:  add equipment and a renter through the UI, check the
       equipment out to the renter, confirm the rental and the reduced
       availability, then return it and confirm availability is restored.
    2. Error:    try to check out an equipment ID that does not exist and
       confirm that no rental is created for the renter.

The application must already be running (see tests/e2e/conftest.py).
Each test creates its own equipment and renter with unique names, so it
does not rely on data from other tests.
"""
import re

from playwright.sync_api import Page, expect

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Column order in the tables of equipment.html, renters.html, rentals.html.
EQUIPMENT_AVAILABLE_COL = 4
RENTAL_DUE_COL, RENTAL_RETURN_COL = 4, 5


# ---------------------------------------------------------------- helpers

def equipment_row(page: Page, name: str):
    """The Equipment table row whose Name cell is exactly `name`."""
    return page.locator("tr").filter(
        has=page.get_by_role("cell", name=name, exact=True))


def renter_row(page: Page, email: str):
    """The Renters table row whose Email cell is exactly `email`."""
    return page.locator("tr").filter(
        has=page.get_by_role("cell", name=email, exact=True))


def rental_rows(page: Page, *, renter_id: str, equipment_id: str = None):
    """Rentals table rows for a renter (and optionally one equipment ID)."""
    condition = f"td[3][normalize-space()='{renter_id}']"
    if equipment_id is not None:
        condition += f" and td[2][normalize-space()='{equipment_id}']"
    return page.locator(f"xpath=//tr[{condition}]")


def add_equipment_via_ui(page: Page, name: str, category: str,
                         total_units: int) -> str:
    """Fill in the Add Equipment form and return the new item's ID."""
    page.goto("/ui/equipment")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Category").fill(category)
    page.get_by_label("Total Units").fill(str(total_units))
    page.get_by_role("button", name="Add Equipment").click()

    row = equipment_row(page, name)
    expect(row).to_have_count(1)
    expect(row.locator("td").nth(EQUIPMENT_AVAILABLE_COL)).to_have_text(
        str(total_units))
    return row.locator("td").first.inner_text().strip()


def add_renter_via_ui(page: Page, name: str, email: str) -> str:
    """Fill in the Add a Renter form and return the new renter's ID."""
    page.goto("/ui/renters")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Email").fill(email)
    page.get_by_role("button", name="Add Renter").click()

    row = renter_row(page, email)
    expect(row).to_have_count(1)
    expect(row.locator("td").nth(1)).to_have_text(name)
    return row.locator("td").first.inner_text().strip()


def check_out_via_ui(page: Page, equipment_id: str, renter_id: str):
    """Submit the Check Out Equipment form on the Rentals page."""
    page.goto("/ui/rentals")
    page.get_by_label("Equipment ID").fill(equipment_id)
    page.get_by_label("Renter ID").fill(renter_id)
    page.get_by_role("button", name="Check Out").click()


# ------------------------------------------------------------------ tests

def test_checkout_and_return_equipment_workflow(page: Page, unique):
    """Success: check out equipment, then return it, through the web UI."""
    equipment_name = f"E2E Cordless Drill {unique}"
    email = f"jane.{unique}@example.com"

    # Arrange: create the equipment (2 units) and the renter via the UI.
    equipment_id = add_equipment_via_ui(page, equipment_name, "Tools", 2)
    renter_id = add_renter_via_ui(page, f"Jane Doe {unique}", email)

    # Act 1: check out one unit to the renter.
    check_out_via_ui(page, equipment_id, renter_id)

    # Assert 1: back on the Rentals page with one active rental listed.
    expect(page).to_have_url(re.compile(r"/ui/rentals$"))
    expect(page.get_by_role("heading", name="Rentals")).to_be_visible()
    rental = rental_rows(page, renter_id=renter_id,
                         equipment_id=equipment_id)
    expect(rental).to_have_count(1)
    expect(rental.locator("td").nth(RENTAL_DUE_COL)).to_have_text(
        DATE_PATTERN)
    expect(rental.locator("td").nth(RENTAL_RETURN_COL)).to_have_text("-")
    expect(rental.get_by_role("button", name="Return")).to_be_visible()

    # Assert 2: the Equipment page now shows 1 of 2 units available.
    page.get_by_role("link", name="Equipment", exact=True).click()
    expect(equipment_row(page, equipment_name).locator("td").nth(
        EQUIPMENT_AVAILABLE_COL)).to_have_text("1")

    # Act 2: return the rental from the Rentals page.
    page.get_by_role("link", name="Rentals", exact=True).click()
    rental.get_by_role("button", name="Return").click()

    # Assert 3: the rental now has a return date and no Return button.
    expect(page).to_have_url(re.compile(r"/ui/rentals$"))
    expect(rental).to_have_count(1)
    expect(rental.locator("td").nth(RENTAL_RETURN_COL)).to_have_text(
        DATE_PATTERN)
    expect(rental.get_by_role("button", name="Return")).to_have_count(0)

    # Assert 4: both units are available again.
    page.get_by_role("link", name="Equipment", exact=True).click()
    expect(equipment_row(page, equipment_name).locator("td").nth(
        EQUIPMENT_AVAILABLE_COL)).to_have_text("2")


def test_checkout_with_unknown_equipment_id_creates_no_rental(page: Page,
                                                              unique):
    """Error: an equipment ID that does not exist is not checked out."""
    equipment_name = f"E2E Pressure Washer {unique}"
    email = f"sam.{unique}@example.com"

    # Arrange: a real renter, plus a real item used as a control, so the
    # only invalid input is the equipment ID.
    control_id = add_equipment_via_ui(page, equipment_name, "Cleaning", 1)
    renter_id = add_renter_via_ui(page, f"Sam Lee {unique}", email)
    unknown_id = str(int(control_id) + 100000)  # IDs only count upward

    # Act: submit the checkout form with the unknown equipment ID.
    check_out_via_ui(page, unknown_id, renter_id)

    # Assert: the user stays on the Rentals page and no rental exists for
    # this renter, with either the unknown ID or any other equipment.
    expect(page).to_have_url(re.compile(r"/ui/rentals$"))
    expect(page.get_by_role("heading", name="Rentals")).to_be_visible()
    expect(page.get_by_role("button", name="Check Out")).to_be_visible()
    expect(rental_rows(page, renter_id=renter_id,
                       equipment_id=unknown_id)).to_have_count(0)
    expect(rental_rows(page, renter_id=renter_id)).to_have_count(0)
    expect(page.get_by_role("cell", name=unknown_id, exact=True)) \
        .to_have_count(0)

    # Assert: the unknown ID was not added to the Equipment list, and the
    # real item's availability was not touched by the failed checkout.
    page.get_by_role("link", name="Equipment", exact=True).click()
    expect(page.get_by_role("cell", name=unknown_id, exact=True)) \
        .to_have_count(0)
    expect(equipment_row(page, equipment_name).locator("td").nth(
        EQUIPMENT_AVAILABLE_COL)).to_have_text("1")
