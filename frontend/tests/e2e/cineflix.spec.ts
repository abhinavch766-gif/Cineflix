import { expect, test } from "@playwright/test";

test.describe("CINEFLIX End-to-End Customer & Admin Flows", () => {
  test("Customer logs in, discovers movie, locks seat, completes simulated payment, and verifies ticket", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(page.getByRole("link", { name: "CINEFLIX" }).first()).toBeVisible();

    // Sign in using seeded Demo Customer fill
    await page.goto("/login");
    await page.getByRole("button", { name: "Demo Customer" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL("/");

    // Navigate to Explore (Now Showing) and open first movie
    await page.goto("/explore?status=NOW_SHOWING");
    await page.locator("a[href^='/movies/']").first().click();
    await expect(page.locator("#showtimes")).toBeVisible();

    // Click first available showtime
    const showLink = page.locator("#showtimes a[href^='/shows/']").first();
    await showLink.click();
    await expect(page.getByText("All Eyes This Way")).toBeVisible();

    // Select first available seat button
    const availableSeat = page
      .locator("button[aria-label*='AVAILABLE']")
      .first();
    await availableSeat.click();

    await page.getByRole("button", { name: /Lock 1 Seat/i }).click();
    await expect(page.getByText(/Hold expires in/i)).toBeVisible();

    // Proceed to checkout and confirm simulated UPI payment
    await page.getByRole("button", { name: /Proceed to Payment/i }).click();
    await expect(page.getByText("Simulated Checkout")).toBeVisible();
    await page.getByRole("button", { name: /Pay/i }).click();

    await expect(page).toHaveURL(/\/my-bookings\?confirmed=CNFX-/);
    await expect(page.getByText("CONFIRMED").first()).toBeVisible();
  });

  test("Admin logs in and views Analytics Overview", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Demo Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/admin/);
    await expect(page.getByText("Executive Analytics")).toBeVisible();
  });
});
