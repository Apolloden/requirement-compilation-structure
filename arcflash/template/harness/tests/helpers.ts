// Lookups in the grader's style (role + exact name), grader-shaped names, and failure context for repairs.
import { test as base, expect, type Locator, type Page } from "@playwright/test";
import { randomBytes } from "node:crypto";
import { NAMED } from "./named";

type Surface = Page | Locator;

export const test = base.extend<{ failureContext: void }>({
  failureContext: [
    async ({ page }, use, testInfo) => {
      const pageErrors: string[] = [];
      const consoleErrors: string[] = [];
      const apiErrors: string[] = [];
      const pending: Promise<void>[] = [];

      page.on("pageerror", (err) => {
        if (pageErrors.length < 5) {
          const stackLine = (err.stack || "").split("\n")[1]?.trim() || "";
          pageErrors.push(stackLine ? `${err.message} (${stackLine})` : err.message);
        }
      });
      page.on("console", (msg) => {
        if (msg.type() === "error" && consoleErrors.length < 5) {
          consoleErrors.push(msg.text().slice(0, 300));
        }
      });
      page.on("response", (res) => {
        if (res.url().includes("/api/") && res.status() >= 400 && apiErrors.length < 10) {
          const req = res.request();
          let path = res.url();
          try {
            const u = new URL(res.url());
            path = u.pathname + u.search;
          } catch { /* keep full url */ }
          const idx = apiErrors.length;
          const head = `${req.method()} ${path} -> ${res.status()}`;
          apiErrors.push(head);
          pending.push(
            res.text()
              .then((body) => {
                const snippet = body.replace(/\s+/g, " ").trim().slice(0, 240);
                if (snippet) apiErrors[idx] = `${head}: ${snippet}`;
              })
              .catch(() => {})
          );
        }
      });
      page.on("requestfailed", (req) => {
        if (req.url().includes("/api/") && apiErrors.length < 10) {
          let path = req.url();
          try {
            const u = new URL(req.url());
            path = u.pathname + u.search;
          } catch { /* keep full url */ }
          apiErrors.push(`${req.method()} ${path} -> FAILED: ${req.failure()?.errorText || "network error"}`);
        }
      });

      await use();
      if (testInfo.status !== testInfo.expectedStatus) {
        if (pending.length) {
          await Promise.race([
            Promise.allSettled(pending),
            new Promise((r) => setTimeout(r, 1000)),
          ]);
        }
        let aria = "";
        try {
          aria = await page.locator("body").ariaSnapshot({ timeout: 2000 });
        } catch {
          aria = "";
        }
        await testInfo.attach("failure-context", {
          body: JSON.stringify({
            url: page.url(),
            aria,
            pageErrors,
            consoleErrors,
            apiErrors,
          }),
          contentType: "application/json",
        });
      }
    },
    { auto: true },
  ],
});

export { expect };

const byRole = (role: Parameters<Page["getByRole"]>[0]) => (surface: Surface, name: string) =>
  surface.getByRole(role, { name, exact: true });

export const link = byRole("link");
export const button = byRole("button");
export const textbox = byRole("textbox");
export const combobox = byRole("combobox");
export const checkbox = byRole("checkbox");
export const radio = byRole("radio");
export const radiogroup = byRole("radiogroup");
export const heading = byRole("heading");
export const region = byRole("region");
export const navigation = byRole("navigation");
export const row = byRole("row");
export const listitem = byRole("listitem");
export const article = byRole("article");
export const group = byRole("group");
export const searchbox = byRole("searchbox");
export const spinbutton = byRole("spinbutton");
export const tab = byRole("tab");
export const tabpanel = byRole("tabpanel");
export const menuitem = byRole("menuitem");
export const grid = byRole("grid");
export const gridcell = byRole("gridcell");
export const cell = byRole("cell");
export const columnheader = byRole("columnheader");
export const rowheader = byRole("rowheader");
export const table = byRole("table");
export const toolbar = byRole("toolbar");
export const tree = byRole("tree");
export const treeitem = byRole("treeitem");
export const listbox = byRole("listbox");
export const option = byRole("option");
export const menu = byRole("menu");
export const form = byRole("form");
export const main = byRole("main");
export const banner = byRole("banner");
export const img = byRole("img");

/** Any other role the requirements state, by its ARIA name, with an exact accessible name. */
export function role(surface: Surface, ariaRole: string, name: string): Locator {
  if (ariaRole === "status" || ariaRole === "alert") return message(surface, ariaRole, name);
  return surface.getByRole(ariaRole as Parameters<Page["getByRole"]>[0], { name, exact: true });
}

/** A message. A status or alert takes its accessible name only from aria-label, never from its text, so a name the
 * requirements give ("Note deleted"(role=status)) is looked up by name, and any other message by its text inside a
 * status or alert element. ArcLaser v2 12306: 53 of 109 first-check failures looked up unnamed messages by name. */
function message(surface: Surface, ariaRole: "status" | "alert", name?: string | RegExp): Locator {
  if (name === undefined) return surface.getByRole(ariaRole);
  if (typeof name === "string" && (NAMED[ariaRole] ?? []).includes(name)) {
    return surface.getByRole(ariaRole, { name, exact: true });
  }
  return surface.getByRole("status").or(surface.getByRole("alert")).filter({ hasText: name });
}

export function status(surface: Surface, name?: string | RegExp): Locator {
  return message(surface, "status", name);
}

/** A field the requirements name by its hint text. */
export function placeholder(surface: Surface, value: string): Locator {
  return surface.getByPlaceholder(value, { exact: true });
}

export function action(surface: Surface, name: string): Locator {
  return button(surface, name).or(link(surface, name));
}

export function dialog(surface: Surface, name?: string): Locator {
  return name === undefined ? surface.getByRole("dialog") : surface.getByRole("dialog", { name, exact: true });
}

export function alert(surface: Surface, name?: string | RegExp): Locator {
  return message(surface, "alert", name);
}

export function text(surface: Surface, value: string): Locator {
  return surface.getByText(value, { exact: true });
}

const hex = (bytes: number) => randomBytes(bytes).toString("hex");

export function uniqueName(baseName: string): string {
  const info = test.info();
  const slug = info.title.replace(/[^A-Za-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60).replace(/-+$/g, "");
  return `${baseName} [${hex(8)}-w${info.workerIndex}-${slug}]`;
}

/** Letters, digits and _ only: for usernames, emails and other values with a fixed format. */
export function uniqueId(baseName: string): string {
  const base = baseName.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "id";
  return `${base}_${hex(5)}w${test.info().workerIndex}`;
}

/** Letters, digits and - only (no spaces or brackets): for repository names, branch names, sheet titles, file paths and URL slugs. */
export function uniqueSlug(baseName: string): string {
  const base = baseName.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "item";
  return `${base}-${hex(4)}-w${test.info().workerIndex}`;
}

export async function invalidateSession(page: Page): Promise<void> {
  const context = page.context();
  const cookies = await context.cookies();
  if (cookies.length === 0) return;
  await context.clearCookies();
  await context.addCookies(cookies.map((c) => ({ ...c, value: `invalid-${hex(8)}` })));
}
