import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const fixture = resolve("test-fixtures", "source.mp4");
const screenshotDir = resolve("../screenshots");
const python = process.env.E2E_PYTHON || "python3";

test.beforeAll(() => {
  execFileSync(python, ["../scripts/test-media.py", fixture]);
  mkdirSync(screenshotDir, { recursive: true });
});

test("desktop home, theme, permissions and input controls", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 980 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Media Downloader" })).toBeVisible();
  if (process.env.CAPTURE_SCREENSHOTS) await page.screenshot({ path: resolve(screenshotDir, "desktop.png"), fullPage: true });
  await page.getByRole("button", { name: "Toggle color theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByLabel("Video URL").fill("https://youtu.be/aB2_Yt4-xyz");
  await page.getByRole("button", { name: "Clear URL" }).click();
  await expect(page.getByLabel("Video URL")).toHaveValue("");
});

test("mobile layout, all official fallback options and readable errors", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Analyze video" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (process.env.CAPTURE_SCREENSHOTS) await page.screenshot({ path: resolve(screenshotDir, "mobile.png"), fullPage: true });
  await page.getByRole("checkbox").check();
  for (const [url, platform] of [
    ["https://youtu.be/aB2_Yt4-xyz", "YouTube"],
    ["https://www.instagram.com/reel/AbCd/", "Instagram"],
    ["https://www.facebook.com/reel/123", "Facebook"],
  ]) {
    await page.getByLabel("Video URL").fill(url);
    await page.getByRole("button", { name: "Analyze video" }).click();
    await expect(page.getByRole("heading", { name: platform + " video" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Official download options" })).toHaveAttribute("href", /^https:\/\//);
  }
  await page.getByLabel("Video URL").fill("https://example.org/video");
  await page.getByRole("button", { name: "Analyze video" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "supported social video link" })).toContainText("supported social video link");
});

test("actual browser upload, preview, MP4 download and cleanup", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Upload a file" }).click();
  await page.getByLabel("Video or audio file").setInputFiles(fixture);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Analyze file" }).click();
  await expect(page.getByRole("heading", { name: "Hadi Test Clip" })).toBeVisible();
  await expect(page.locator(".preview:not(.preview-empty)")).toBeVisible();
  if (process.env.CAPTURE_SCREENSHOTS) await page.screenshot({ path: resolve(screenshotDir, "desktop-preview.png"), fullPage: true });
  await page.getByLabel("Download format").selectOption("mp4-360");
  await page.getByRole("button", { name: "Prepare download" }).click();
  const ready = page.getByRole("link", { name: "Save file" });
  await expect(ready).toBeVisible();
  const pending = page.waitForEvent("download");
  await ready.click();
  const download = await pending;
  expect(download.suggestedFilename()).toBe("Hadi Test Clip.mp4");
  const path = await download.path();
  expect(readFileSync(path).length).toBeGreaterThan(1000);
  const parsed = JSON.parse(execFileSync("ffprobe", ["-v", "error", "-show_streams", "-of", "json", path], { encoding: "utf8" }));
  expect(parsed.streams.find((stream: { codec_type: string }) => stream.codec_type === "video").height).toBe(360);
  await page.getByRole("button", { name: "Delete temporary files" }).click();
  await expect(page.getByRole("status")).toContainText("Cancelled");
  await expect(ready).toHaveCount(0);
});
