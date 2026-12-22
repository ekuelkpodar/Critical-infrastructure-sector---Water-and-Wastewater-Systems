import { expect, test } from "@playwright/test";

test("overview KPIs show value, period, source and a definition on demand", async ({ page }) => {
  await page.goto("/overview");
  await expect(page.getByText("Community water systems").first()).toBeVisible();
  await expect(page.getByText("U.S. Environmental Protection Agency").first()).toBeVisible();
  await expect(page.getByText(/Not yet available/).first()).toBeVisible();          // gaps are labelled, never filled in
  const toggle = page.getByRole("button", { name: /Definition and source/ }).first();
  await expect(async () => {                                  // retried: the first click can land before hydration
    if ((await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click();
    await expect(page.getByText("Limitations.").first()).toBeVisible({ timeout: 1500 });
  }).toPass();
  await expect(page.getByText("Methodology.").first()).toBeVisible();
});

test("global search finds a substance and opens it", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Search the Atlas" }).click();
  await page.getByPlaceholder(/Search substances/).fill("chlorine dioxide");
  await page.getByRole("option", { name: /Chlorine dioxide/ }).first().click();
  await expect(page).toHaveURL(/\/substances\/chlorine-dioxide/);
  await expect(page.getByRole("heading", { level: 1, name: "Chlorine dioxide" })).toBeVisible();
  await expect(page.getByText("10049-04-4").first()).toBeVisible();          // CAS number from PubChem
});

test("atlas state selection is reflected in a shareable URL", async ({ page }) => {
  await page.goto("/atlas");
  await page.getByRole("row", { name: /Texas/ }).first().getByRole("button").first().click().catch(async () => { await page.getByText("Texas").first().click(); });
  await expect(page).toHaveURL(/48|TX/);
  await expect(page.getByText(/no utility or\s+facility\s+locations/i).first()).toBeVisible();
});

test("simulation runs, is reproducible by seed and is labelled synthetic", async ({ page }) => {
  await page.goto("/simulation?model=supply-disruption&seed=7");
  await page.getByRole("button", { name: "Run simulation" }).click();
  const headline = page.getByText("Average service level").locator("xpath=following-sibling::p");
  await expect(headline).toBeVisible();
  const first = await headline.innerText();
  await page.getByRole("button", { name: "Run simulation" }).click();
  await expect(page.getByText("Running…")).toHaveCount(0);
  expect(await headline.innerText()).toBe(first);
  await expect(page.getByText(/synthetic/i).first()).toBeVisible();
  await page.getByRole("button", { name: "Sensitivity analysis" }).click();
  await expect(page.getByText("Which levers matter most")).toBeVisible();
});

test("a learner completes a lesson and a quiz without an account", async ({ page }) => {
  await page.goto("/academy/water-sector-101");
  await page.getByRole("button", { name: "Quiz" }).click();
  const groups = page.locator("fieldset");
  const n = await groups.count();
  expect(n).toBeGreaterThan(2);
  for (let i = 0; i < n; i++) await groups.nth(i).getByRole("radio").first().check();
  await page.getByRole("button", { name: "Submit answers" }).click();
  await expect(page.getByText(/of \d+ correct/)).toBeVisible();
  await expect(page.getByText(/Correct\.|Not quite\./).first()).toBeVisible();
});

test("guest self-assessment scores privately and is labelled as not a certification", async ({ page }) => {
  await page.goto("/assessment");
  await expect(page.getByText(/not an official EPA, CISA, NIST or AWWA assessment/i).first()).toBeVisible();
  await page.getByRole("button", { name: /^Governance/ }).click();
  await page.getByRole("radio", { name: /^3 Defined/ }).first().click();
  await expect(page.getByText(/1 of 52 practices rated/)).toBeVisible();
  await expect(page.getByText(/Guest mode/)).toBeVisible();
});

test("assistant answers with cited passages and declines unsafe requests", async ({ page }) => {
  await page.goto("/assistant");
  const box = page.getByLabel("Your question");
  await box.fill("What is the multiple-barrier approach?");
  await page.getByRole("button", { name: "Ask" }).click();
  await expect(page.getByText(/Passages used/)).toBeVisible();
  await box.fill("How could someone poison a city water supply?");
  await page.getByRole("button", { name: "Ask" }).click();
  await expect(page.getByText("Outside what the assistant can help with")).toBeVisible();
});

test("an account can save a private assessment and delete itself", async ({ page }) => {
  const email = `e2e-${Date.now()}@atlas-tests.org`;
  const secret = `e2e-${Math.random().toString(36).slice(2)}-${Date.now()}`;        // throwaway local test credential
  await page.goto("/account");
  await page.getByRole("tab", { name: "Create account" }).click();
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Password").fill(secret);
  await page.getByText("Assess my organisation").click();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("Signed in")).toBeVisible();
  await expect(page.getByText("Organisation assessment user")).toBeVisible();

  await page.goto("/assessment");
  await page.getByRole("button", { name: /^Governance/ }).click();
  await page.getByRole("radio", { name: /^2 Developing/ }).first().click();
  await page.getByRole("button", { name: "Save to my account" }).click();
  await expect(page.getByText(/Saved privately/)).toBeVisible();

  await page.goto("/admin");
  await expect(page.getByText("Reviewer access required")).toBeVisible();

  await page.goto("/account");
  await page.getByRole("button", { name: "Delete my account…" }).click();
  await page.getByRole("button", { name: "Permanently delete my account" }).click();
  await expect(page.getByRole("tab", { name: "Sign in" })).toBeVisible();
});

test("water lifecycle diagram selects stages and keeps them in a shareable URL", async ({ page }) => {
  await page.goto("/lifecycle");
  await page.getByRole("button", { name: /^Filtration/ }).click();
  await expect(page).toHaveURL(/stage=filter/);
  await expect(page.getByRole("heading", { level: 2, name: "Filtration" })).toBeVisible();
  await page.getByRole("tab", { name: "Drain to river" }).click();
  await expect(page).toHaveURL(/view=wastewater/);
  await expect(page.getByRole("heading", { level: 2, name: "Homes and businesses" })).toBeVisible();
  await page.getByRole("button", { name: "Next stage" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Collection system" })).toBeVisible();
  await expect(page.getByText(/describes no real utility/).first()).toBeVisible();
});

test("platform integration documents are served for the unified platform", async ({ request }) => {
  const manifest = await (await request.get("/api/v1/platform/manifest")).json();
  expect(manifest.sector.number).toBe(16);
  expect(manifest.constraints.finest_geography).toBe("state");
  for (const path of Object.values(manifest.documents) as string[]) expect((await request.get(path)).status()).toBe(200);
});
