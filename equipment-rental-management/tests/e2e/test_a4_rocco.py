"""Assignment 4 browser-based E2E tests for Member B, Rocco DeStefano."""

from playwright.sync_api import Page, expect


def test_delete_existing_renter(page: Page, unique):
    """Add a renter, delete that renter, and verify the deletion after reload."""
    name = f"Alex Taylor {unique}"
    email = f"alex.{unique}@example.com"

    # Arrange: create the renter through the UI and verify the row exists.
    page.goto("/ui/renters")
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_role("button", name="Add Renter").click()

    renter_row = page.get_by_role("row").filter(
        has=page.get_by_role("cell", name=email, exact=True)
    )
    expect(renter_row).to_have_count(1)
    expect(renter_row.get_by_role("cell", name=name, exact=True)).to_be_visible()

    # Act: delete this renter, accepting the confirmation if one appears.
    page.once("dialog", lambda dialog: dialog.accept())
    renter_row.get_by_role("button", name="Delete").click()

    # Assert: the renter is gone immediately and after reloading the list.
    expect(page.get_by_role("heading", name="Renters", exact=True)).to_be_visible()
    expect(renter_row).to_have_count(0)

    page.reload()
    expect(page.get_by_role("heading", name="Renters", exact=True)).to_be_visible()
    expect(renter_row).to_have_count(0)

def test_add_renter_with_malformed_email(page: Page, unique):
    """Verify that the form rejects an email missing @ and creates no renter."""
    name = f"Sam Morgan {unique}"
    invalid_email = f"sam.{unique}.example.com"

    # Arrange: fill both required fields so the email format is the only error.
    page.goto("/ui/renters")
    page.get_by_label("Name", exact=True).fill(name)
    email_field = page.get_by_label("Email", exact=True)
    email_field.fill(invalid_email)

    # Act: attempt to add the renter through the form.
    page.get_by_role("button", name="Add Renter").click()

    # Assert: Chromium keeps focus on the email field and flags its format.
    expect(email_field).to_be_focused()
    expect(email_field).to_have_value(invalid_email)
    assert email_field.evaluate("(field) => field.validity.typeMismatch")

    # Reload the renters list and verify that no matching record was created.
    page.reload()
    expect(page.get_by_role("heading", name="Renters", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name=invalid_email, exact=True)).to_have_count(0)